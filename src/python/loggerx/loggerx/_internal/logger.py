"""The loggers, on top of the standard `logging` package.

A tree of loggers maps onto one `logging.RootLogger`, created for the tree
and registered nowhere, with a `logging.Manager` of its own, so that it
shares nothing with the other users of `logging`, not even
`logging.disable`. The `RootLogger` holds the level of the tree, and its
single handler, a `_TreeHandler`, holds the formatter and the destination:
a capture, a `logging.handlers.RotatingFileHandler`, or stderr. A `Logger`
is a component over that `RootLogger`: each entry is a `logging.LogRecord`
whose `name` is the component. See Logger and Child Loggers in
specs/user-api.md.
"""

import abc
import contextlib
import logging
import logging.handlers
import os
import sys
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any, TextIO

from .capture import CaptureBuffer, LoggerCapture
from .config import (
    STDERR_LOG_FILE,
    LoggerConfig,
    clamp_backup_num,
    new_logger_config,
)
from .entry import EXTRA_ATTR, JSONFormatter, TextFormatter
from .errors import (
    LOGGER_ERROR_CODE_CAPTURE_ACTIVE,
    LOGGER_ERROR_CODE_CLOSE_FAILED,
    LOGGER_ERROR_CODE_INVALID_ARGUMENT,
    LOGGER_ERROR_CODE_INVALID_CONFIG,
    LoggerError,
)
from .levels import LIB_LEVEL, LogLevel, as_level

_PANIC, _FATAL, _ERROR, _WARNING, _INFO, _DEBUG, _TRACE = LIB_LEVEL


class Logger(abc.ABC):
    """Writes the entries of a component, and acts on the tree of loggers
    it belongs to; see Logger in specs/user-api.md.

    The level methods take the fields of the entry in `extra`; see Extra
    in specs/user-api.md. `set_level`, `close`, `start_capture` and
    `stop_capture` act on the whole tree: they are for the code that
    created the root, and its tests, and a library calls none of them.
    Every method may be called from any thread.
    """

    @abc.abstractmethod
    def trace(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_TRACE`, with the message `msg`
        and the fields of `extra`, if the level is enabled."""

    @abc.abstractmethod
    def debug(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_DEBUG`, with the message `msg`
        and the fields of `extra`, if the level is enabled."""

    @abc.abstractmethod
    def info(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_INFO`, with the message `msg`
        and the fields of `extra`, if the level is enabled."""

    @abc.abstractmethod
    def warning(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_WARNING`, with the message `msg`
        and the fields of `extra`, if the level is enabled."""

    @abc.abstractmethod
    def error(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_ERROR`, with the message `msg`
        and the fields of `extra`, if the level is enabled."""

    @abc.abstractmethod
    def fatal(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_FATAL`, if the level is
        enabled, flushes the log, then exits the process with status 1,
        through `os._exit`, even during a capture."""

    @abc.abstractmethod
    def panic(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Writes an entry of level `LOG_LEVEL_PANIC`, then raises
        `RuntimeError(msg)`."""

    @abc.abstractmethod
    def child_logger(self, comp: str) -> "Logger":
        """Returns a child logger, whose component is `comp`, or, if `comp`
        is "+<name>", <name> under this logger's component; see Child
        Loggers in specs/user-api.md."""

    @abc.abstractmethod
    def set_level(self, level: LogLevel) -> None:
        """Sets the level of the tree.

        Raises `LoggerError` with `LOGGER_ERROR_CODE_INVALID_ARGUMENT` for
        a value that is not a `LogLevel`.
        """

    @abc.abstractmethod
    def close(self) -> None:
        """Closes the log file of the tree, if any; the tree then writes to
        stderr.

        Raises `LoggerError` with `LOGGER_ERROR_CODE_CLOSE_FAILED` if
        closing the file fails.
        """

    @abc.abstractmethod
    def start_capture(self, max_size: int) -> None:
        """Sends the entries of the tree to a capture of `max_size` bytes, 0
        for no limit; see Testing Support in specs/user-api.md.

        Raises `LoggerError` with `LOGGER_ERROR_CODE_CAPTURE_ACTIVE` if the
        tree already has a capture, and with
        `LOGGER_ERROR_CODE_INVALID_ARGUMENT` for a negative `max_size`.
        """

    @abc.abstractmethod
    def stop_capture(self) -> LoggerCapture:
        """Ends the capture of the tree, and returns what it holds; see
        Testing Support in specs/user-api.md."""


# ----------------------------------------------------------------------------
# Dependencies


def open_log_file(path: str, max_size: int, max_backups: int) -> logging.Handler:
    """Opens the log file at `path`, rotated at `max_size` bytes, 0 for
    never, with `max_backups` older files; see Log File in
    specs/user-api.md.

    `RotatingFileHandler` opens the file at once, so that a file that
    cannot be opened, or whose directory is missing, raises `OSError` here,
    and a path with a NUL `ValueError`. The file is UTF-8, with a lone
    surrogate, e.g. of a file name that is not UTF-8, escaped as stderr and
    the capture escape it, rather than losing the entry.
    """
    return logging.handlers.RotatingFileHandler(
        path,
        maxBytes=max_size,
        backupCount=max_backups,
        encoding="utf-8",
        errors="backslashreplace",
    )


def _stderr() -> TextIO:
    # Read at each entry, so that a redirection of sys.stderr applies.
    return sys.stderr


@dataclass(frozen=True)
class _Deps:
    """What a tree takes from the outside world, so that the tests can
    replace it."""

    stderr: Callable[[], TextIO] = _stderr
    """Returns the destination without a log file."""

    open_file: Callable[[str, int, int], logging.Handler] = open_log_file
    """Opens a log file; see `open_log_file`."""

    exit: Callable[[int], None] = os._exit
    """Ends the process, without the cleanup of `sys.exit`, as `Fatal`
    requires."""


# ----------------------------------------------------------------------------
# Constructors


def new_root_logger(cfg: LoggerConfig) -> Logger:
    """Returns the root logger of a new tree, configured with `cfg`. Its
    component is empty, so that its own entries have no `comp` field.

    Raises `LoggerError` with `LOGGER_ERROR_CODE_INVALID_CONFIG` for an
    invalid value of `cfg`, e.g. a negative `LogFileMaxSize`, or a log file
    that cannot be opened. With the defaults of `new_logger_config`, it
    cannot fail.

    The program calls it once, at startup, keeps the root, and calls
    `close` at exit. See NewRootLogger in specs/user-api.md.
    """
    return _new_root_logger(cfg, _Deps())


def _new_root_logger(cfg: LoggerConfig, deps: _Deps) -> Logger:
    level = _check_config(cfg, with_file=True)
    file = None
    if cfg.LogFile not in ("", STDERR_LOG_FILE):
        backups = clamp_backup_num(cfg.LogFileMaxBackupNum)
        try:
            file = deps.open_file(cfg.LogFile, cfg.LogFileMaxSize, backups)
        except (OSError, ValueError) as e:
            raise LoggerError(
                LOGGER_ERROR_CODE_INVALID_CONFIG,
                f"cannot open the log file {cfg.LogFile}: {_reason(e)}",
            ) from e
    return _Tree(cfg, level, file, None, deps).root()


def new_default_root_logger() -> Logger:
    """Returns the root logger of a new tree, configured with the defaults
    of `new_logger_config`: plain text to stderr, at `LOG_LEVEL_INFO`.

    It is `new_root_logger` for a program that needs no configuration, and
    raises no `LoggerError`, since the defaults cannot fail. See
    NewDefaultRootLogger in specs/user-api.md.
    """
    return new_root_logger(new_logger_config())


def new_capture_logger(cfg: LoggerConfig, max_size: int) -> Logger:
    """Returns the root logger of a new tree, configured with `cfg` but for
    its log file, whose entries go to a capture of `max_size` bytes, 0 for
    no limit, until `stop_capture`.

    It checks only the fields of `cfg` that it uses, and raises
    `LoggerError` as `new_root_logger` does, or with
    `LOGGER_ERROR_CODE_INVALID_ARGUMENT` for a negative `max_size`. See
    Testing Support in specs/user-api.md.
    """
    return _new_capture_logger(cfg, max_size, _Deps())


def _new_capture_logger(cfg: LoggerConfig, max_size: int, deps: _Deps) -> Logger:
    level = _check_config(cfg, with_file=False)
    _check_max_size(max_size)
    return _Tree(cfg, level, None, CaptureBuffer(max_size), deps).root()


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_config(cfg: LoggerConfig, with_file: bool) -> LogLevel:
    """Returns the level of `cfg`, after checking the fields that the tree
    uses, those of the log file if `with_file`; Python does not check the
    types of a dataclass's fields."""
    problems = []
    for name in ("UseJSON", "DisableSrcFile"):
        value = getattr(cfg, name)
        if not isinstance(value, bool):
            problems.append(f"{name}: want a bool, got {value!r}")
    level = as_level(cfg.LogLevel)
    if level is None:
        problems.append(f"invalid log level {cfg.LogLevel!r}")
    if with_file:
        if not isinstance(cfg.LogFile, str):
            problems.append(f"LogFile: want a string, got {cfg.LogFile!r}")
        for name in ("LogFileMaxSize", "LogFileMaxBackupNum"):
            value = getattr(cfg, name)
            if not _is_int(value):
                problems.append(f"{name}: want an integer, got {value!r}")
        if _is_int(cfg.LogFileMaxSize) and cfg.LogFileMaxSize < 0:
            problems.append(f"negative log file max size {cfg.LogFileMaxSize}")
    if problems or level is None:
        raise LoggerError(LOGGER_ERROR_CODE_INVALID_CONFIG, "; ".join(problems))
    return level


def _check_max_size(max_size: int) -> None:
    if not _is_int(max_size):
        raise LoggerError(
            LOGGER_ERROR_CODE_INVALID_ARGUMENT,
            f"want an integer max_size, got {max_size!r}",
        )
    if max_size < 0:
        raise LoggerError(
            LOGGER_ERROR_CODE_INVALID_ARGUMENT, f"negative max_size {max_size}"
        )


def _reason(e: Exception) -> str:
    """Returns the reason of `e`, e.g. "Permission denied", without the
    path, which the caller writes."""
    return getattr(e, "strerror", None) or str(e)


# ----------------------------------------------------------------------------
# Tree


class _TreeHandler(logging.Handler):
    """The handler of a tree, which writes each entry to its destination:
    the capture if any, else the log file if any, else stderr.

    `Handler.handle` calls `emit` under `self.lock`, which the destination
    switches take too, so that the entries of concurrent calls never
    interleave, and a switch waits for the entry being written.
    """

    def __init__(
        self,
        formatter: logging.Formatter,
        stderr: Callable[[], TextIO],
        file: logging.Handler | None,
        capture: CaptureBuffer | None,
    ) -> None:
        super().__init__()
        self.setFormatter(formatter)
        self._stderr = stderr
        self._file = file  # self.lock; None without a log file, and after close
        self._capture = capture  # self.lock; None without a capture

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if self._capture is not None:
                line = self.format(record) + "\n"
                self._capture.write(line.encode("utf-8", "backslashreplace"))
            elif self._file is not None:
                # It rotates, then writes; it handles its own errors.
                self._file.emit(record)
            else:
                stream = self._stderr()
                stream.write(self.format(record) + "\n")
                stream.flush()
        except RecursionError:  # as logging.StreamHandler does
            raise
        except Exception:
            self.handleError(record)

    def flush(self) -> None:
        with self._locked():
            if self._capture is not None:
                return
            if self._file is not None:
                self._file.flush()
            else:
                self._stderr().flush()

    def start_capture(self, capture: CaptureBuffer) -> bool:
        """Sends the entries to `capture`, unless there is a capture
        already; tells whether it did."""
        with self._locked():
            if self._capture is not None:
                return False
            self._capture = capture
            return True

    def stop_capture(self) -> CaptureBuffer | None:
        """Ends the capture, and returns it, None if there was none."""
        with self._locked():
            capture, self._capture = self._capture, None
            return capture

    def detach_file(self) -> logging.Handler | None:
        """Stops writing to the log file, and returns its handler, for the
        caller to close outside the lock; None if there is none."""
        with self._locked():
            file, self._file = self._file, None
            return file

    def _locked(self) -> AbstractContextManager[Any]:
        """Returns `self.lock`, which `Handler.__init__` always creates."""
        assert self.lock is not None
        return self.lock


class _Tree:
    """What the loggers of a tree share; see Child Loggers in
    specs/user-api.md."""

    def __init__(
        self,
        cfg: LoggerConfig,
        level: LogLevel,
        file: logging.Handler | None,
        capture: CaptureBuffer | None,
        deps: _Deps,
    ) -> None:
        formatter_class = JSONFormatter if cfg.UseJSON else TextFormatter
        formatter = formatter_class(cfg.DisableSrcFile)
        if file is not None:
            file.setFormatter(formatter)
        self.handler = _TreeHandler(formatter, deps.stderr, file, capture)
        # A Manager of its own: Logger.setLevel clears the level cache of
        # isEnabledFor through the manager, and logging.disable sets the
        # manager of the loggers of logging.getLogger.
        self.lg = logging.RootLogger(LIB_LEVEL[level])
        self.lg.manager = logging.Manager(self.lg)
        self.lg.addHandler(self.handler)
        self.disable_src = cfg.DisableSrcFile
        self.log_file = cfg.LogFile
        self.exit = deps.exit

    def root(self) -> Logger:
        return _Logger(self, "")


# ----------------------------------------------------------------------------
# Logger


def child_comp(parent: str, comp: str) -> str:
    """Returns the component of a child of a logger of component `parent`,
    given `comp`; see Child Loggers in specs/user-api.md."""
    if not comp.startswith("+"):
        return comp
    return f"{parent}.{comp[1:]}" if parent else comp[1:]


class _Logger(Logger):
    """Implements `Logger`: a component of a tree.

    Each level method checks the level with `Logger.isEnabledFor`, a
    dictionary lookup, before anything else; see Performance in AGENTS.md.
    """

    def __init__(self, tree: _Tree, comp: str) -> None:
        self._tree = tree
        self._lg = tree.lg
        self._comp = comp

    def trace(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        if self._lg.isEnabledFor(_TRACE):
            self._log(_TRACE, msg, extra)

    def debug(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        if self._lg.isEnabledFor(_DEBUG):
            self._log(_DEBUG, msg, extra)

    def info(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        if self._lg.isEnabledFor(_INFO):
            self._log(_INFO, msg, extra)

    def warning(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        if self._lg.isEnabledFor(_WARNING):
            self._log(_WARNING, msg, extra)

    def error(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        if self._lg.isEnabledFor(_ERROR):
            self._log(_ERROR, msg, extra)

    def fatal(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Implements `Logger.fatal`; it exits even if the level is
        disabled, or if flushing the log fails, e.g. on a closed stderr:
        the process is exiting, and the log has nowhere to report it."""
        if self._lg.isEnabledFor(_FATAL):
            self._log(_FATAL, msg, extra)
        with contextlib.suppress(Exception):
            self._tree.handler.flush()
        self._tree.exit(1)

    def panic(self, msg: str, extra: dict[str, Any] | None = None) -> None:
        """Implements `Logger.panic`; the panic level, the most severe, is
        always enabled."""
        self._log(_PANIC, msg, extra)
        raise RuntimeError(msg)

    def _log(self, level: int, msg: str, extra: dict[str, Any] | None) -> None:
        """Writes an entry of `level`, called by a level method, called by
        the user's code: the src field is the caller two frames up.

        The record is a `LogRecord` rather than one of `Logger.makeRecord`,
        which would use the global factory of `logging.setLogRecordFactory`.
        """
        if self._tree.disable_src:
            path, line = "", 0
        else:
            frame = sys._getframe(2)
            path, line = frame.f_code.co_filename, frame.f_lineno
        record = logging.LogRecord(self._comp, level, path, line, msg, None, None)
        setattr(record, EXTRA_ATTR, extra)
        self._lg.handle(record)

    def child_logger(self, comp: str) -> Logger:
        return _Logger(self._tree, child_comp(self._comp, comp))

    def set_level(self, level: LogLevel) -> None:
        lvl = as_level(level)
        if lvl is None:
            raise LoggerError(
                LOGGER_ERROR_CODE_INVALID_ARGUMENT, f"invalid level {level!r}"
            )
        self._lg.setLevel(LIB_LEVEL[lvl])

    def close(self) -> None:
        """Implements `Logger.close`. The handler of the file closes it even
        if flushing it fails, so that the file is released either way."""
        file = self._tree.handler.detach_file()
        if file is None:
            return
        try:
            file.close()
        except OSError as e:
            raise LoggerError(
                LOGGER_ERROR_CODE_CLOSE_FAILED,
                f"cannot close the log file {self._tree.log_file}: {_reason(e)}",
            ) from e

    def start_capture(self, max_size: int) -> None:
        _check_max_size(max_size)
        if not self._tree.handler.start_capture(CaptureBuffer(max_size)):
            raise LoggerError(
                LOGGER_ERROR_CODE_CAPTURE_ACTIVE, "the tree already has a capture"
            )

    def stop_capture(self) -> LoggerCapture:
        capture = self._tree.handler.stop_capture()
        return capture.capture() if capture is not None else LoggerCapture()
