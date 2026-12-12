"""Tests of the loggers: Logger, NewRootLogger and Testing Support in
specs/user-api.md."""

import contextlib
import io
import logging
import os
import sys
import tempfile
import unittest
from dataclasses import dataclass, replace
from typing import Any

from loggerx._internal.capture import LoggerCapture
from loggerx._internal.config import LoggerConfig
from loggerx._internal.errors import (
    LOGGER_ERROR_CODE_CAPTURE_ACTIVE,
    LOGGER_ERROR_CODE_CLOSE_FAILED,
    LOGGER_ERROR_CODE_INVALID_ARGUMENT,
    LOGGER_ERROR_CODE_INVALID_CONFIG,
    LoggerError,
    LoggerErrorCode,
)
from loggerx._internal.levels import (
    LOG_LEVEL_DEBUG,
    LOG_LEVEL_FATAL,
    LOG_LEVEL_PANIC,
    LOG_LEVEL_TRACE,
    LogLevel,
    log_level_name,
)
from loggerx._internal.logger import (
    Logger,
    _new_capture_logger,
    _new_root_logger,
    child_comp,
    new_default_root_logger,
)

from .doubles import (
    BrokenStream,
    CloseFailsHandler,
    Doubles,
    lines,
    parse_text,
    run_threads,
)


def capture_logger(doubles: Doubles, **cfg: Any) -> Logger:
    """Returns the root of a tree that captures, with no size limit."""
    return _new_capture_logger(replace(LoggerConfig(), **cfg), 0, doubles.deps())


def entries(log: Logger) -> list[dict[str, str]]:
    """Ends the capture of the tree of `log`, and returns its entries."""
    return [parse_text(line) for line in lines(log.stop_capture().Output)]


def this_line() -> int:
    """Returns the line of the call."""
    return sys._getframe(1).f_lineno


# ----------------------------------------------------------------------------
# Child loggers


CHILD_COMP_CASES = [
    # (name, parent, comp, want)
    ("absolute", "myapp", "other", "other"),
    ("absoluteFromRoot", "", "myapp", "myapp"),
    ("plusUnderParent", "myapp", "+db", "myapp.db"),
    ("plusUnderRoot", "", "+db", "db"),
    ("plusTwice", "myapp.db", "+pool", "myapp.db.pool"),
    ("empty", "myapp", "", ""),
    ("plusOnly", "myapp", "+", "myapp."),
]


class ChildCompTest(unittest.TestCase):
    def test_cases(self) -> None:
        for name, parent, comp, want in CHILD_COMP_CASES:
            with self.subTest(name):
                self.assertEqual(child_comp(parent, comp), want)

    def test_tree(self) -> None:
        """A child shares the tree: its entries go to the same capture."""
        root = capture_logger(Doubles())
        log = root.child_logger("myapp")
        log.info("a")
        log.child_logger("+db").info("b")
        root.info("c")
        got = [(e.get("comp"), e["msg"]) for e in entries(root)]
        self.assertEqual(got, [("myapp", "a"), ("myapp.db", "b"), (None, "c")])


# ----------------------------------------------------------------------------
# Levels


_LEVEL_METHODS = ["panic", "fatal", "error", "warning", "info", "debug", "trace"]


@dataclass
class LevelCase:
    name: str
    tree_level: LogLevel
    method: str
    want_entry: bool


# Every method but panic and fatal, at every level of the tree: an entry is
# written if its level is at least as severe as the tree's.
LEVEL_CASES = [
    LevelCase(f"{method}At{log_level_name[tree]}", LogLevel(tree), method, m <= tree)
    for tree in range(7)
    for m, method in enumerate(_LEVEL_METHODS)
    if m > LOG_LEVEL_FATAL
]


class LevelTest(unittest.TestCase):
    def run_case(self, case: LevelCase) -> None:
        log = capture_logger(Doubles(), LogLevel=case.tree_level)
        getattr(log, case.method)("m")
        got = entries(log)
        if not case.want_entry:
            self.assertEqual(got, [])
            return
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["lvl"], case.method)

    def test_cases(self) -> None:
        for case in LEVEL_CASES:
            with self.subTest(case.name):
                self.run_case(case)

    def test_disabled_formats_nothing(self) -> None:
        """A disabled entry costs a level check: its values are not read."""
        reads = []

        class Spy:
            def __str__(self) -> str:
                reads.append(1)
                return "spy"

        log = capture_logger(Doubles())
        log.debug("m", {"v": Spy()})
        log.trace("m", {"v": Spy()})
        self.assertEqual(reads, [])
        self.assertEqual(entries(log), [])

    def test_set_level(self) -> None:
        """SetLevel through any logger applies to the loggers created
        before it, and an invalid level leaves it unchanged."""
        root = capture_logger(Doubles())
        log = root.child_logger("myapp")
        log.debug("hidden")
        root.set_level(LOG_LEVEL_DEBUG)
        log.debug("shown")
        for invalid in (7, -1, True, "debug", None, 4.0):
            with self.subTest(invalid=invalid), self.assertRaises(LoggerError) as cm:
                log.set_level(invalid)  # type: ignore[arg-type]
            self.assertEqual(cm.exception.Code, LOGGER_ERROR_CODE_INVALID_ARGUMENT)
        log.debug("still shown")
        log.set_level(6)  # type: ignore[arg-type]  # an int that is a LogLevel
        log.trace("trace")
        msgs = [e["msg"] for e in entries(root)]
        self.assertEqual(msgs, ["shown", "still shown", "trace"])

    def test_fatal(self) -> None:
        """Fatal writes its entry, flushes, then exits with status 1."""
        doubles = Doubles()
        log = _new_root_logger(LoggerConfig(), doubles.deps())
        log.fatal("bye", {"code": 3})
        got = [parse_text(line) for line in lines(doubles.stderr.getvalue())]
        self.assertEqual(
            [(e["lvl"], e["msg"], e["code"]) for e in got], [("fatal", "bye", "3")]
        )
        self.assertEqual(doubles.exit.codes, [1])
        self.assertGreaterEqual(doubles.stderr.flushes, 2)  # the entry, then fatal

    def test_fatal_flush_fails(self) -> None:
        """Fatal exits even if flushing the log fails."""
        doubles = Doubles()
        deps = replace(doubles.deps(), stderr=BrokenStream)
        log = _new_root_logger(LoggerConfig(), deps)
        with contextlib.redirect_stderr(io.StringIO()):  # logging's report
            log.fatal("bye")
        self.assertEqual(doubles.exit.codes, [1])

    def test_fatal_disabled(self) -> None:
        """Fatal exits even if its level is disabled."""
        doubles = Doubles()
        log = capture_logger(doubles, LogLevel=LOG_LEVEL_PANIC)
        log.fatal("bye")
        self.assertEqual(entries(log), [])
        self.assertEqual(doubles.exit.codes, [1])

    def test_panic(self) -> None:
        """Panic writes its entry, at any level, then raises RuntimeError."""
        log = capture_logger(Doubles(), LogLevel=LOG_LEVEL_PANIC)
        with self.assertRaises(RuntimeError) as cm:
            log.panic("boom")
        self.assertEqual(str(cm.exception), "boom")
        self.assertEqual(
            [(e["lvl"], e["msg"]) for e in entries(log)], [("panic", "boom")]
        )


# ----------------------------------------------------------------------------
# Fields that depend on the logger


class SrcTest(unittest.TestCase):
    def test_src_is_caller(self) -> None:
        """src is the file and line of the call to the level method."""
        log = capture_logger(Doubles(), LogLevel=LOG_LEVEL_TRACE)
        want = []
        for method in _LEVEL_METHODS[2:]:
            want.append(f"test_logger.py:{this_line() + 1}")
            getattr(log, method)("m")
        with self.assertRaises(RuntimeError):
            want.append(f"test_logger.py:{this_line() + 1}")
            log.panic("m")
        self.assertEqual([e["src"] for e in entries(log)], want)

    def test_disable_src(self) -> None:
        log = capture_logger(Doubles(), DisableSrcFile=True)
        log.info("m")
        self.assertNotIn("src", entries(log)[0])

    def test_json(self) -> None:
        log = capture_logger(Doubles(), UseJSON=True)
        log.child_logger("c").info("m", {"n": 1})
        output = log.stop_capture().Output.decode()
        self.assertRegex(
            output,
            r'^\{"ts":"[^"]+","lvl":"info","comp":"c","src":"test_logger.py:\d+","msg":"m","n":1\}\n$',
        )


# ----------------------------------------------------------------------------
# NewRootLogger and the destinations


@dataclass
class ConfigErrorCase:
    name: str
    cfg: dict[str, Any]
    want_text: str
    capture_too: bool = True  # new_capture_logger reports it as well


CONFIG_ERROR_CASES = [
    ConfigErrorCase("invalidLevel", {"LogLevel": 7}, "invalid log level 7"),
    ConfigErrorCase("boolLevel", {"LogLevel": True}, "invalid log level True"),
    ConfigErrorCase("useJSONType", {"UseJSON": 1}, "UseJSON: want a bool, got 1"),
    ConfigErrorCase(
        "negativeSize", {"LogFileMaxSize": -1}, "negative log file max size -1", False
    ),
    ConfigErrorCase(
        "sizeType",
        {"LogFileMaxSize": "10MB"},
        "LogFileMaxSize: want an integer, got '10MB'",
        False,
    ),
    ConfigErrorCase(
        "manyProblems",
        {"LogLevel": -1, "LogFile": None, "LogFileMaxBackupNum": 1.0},
        "invalid log level -1; LogFile: want a string, got None; "
        "LogFileMaxBackupNum: want an integer, got 1.0",
    ),
]


class NewRootLoggerTest(unittest.TestCase):
    def test_config_errors(self) -> None:
        for case in CONFIG_ERROR_CASES:
            with self.subTest(case.name):
                cfg = replace(LoggerConfig(), **case.cfg)
                with self.assertRaises(LoggerError) as cm:
                    _new_root_logger(cfg, Doubles().deps())
                self.assertEqual(cm.exception.Code, LOGGER_ERROR_CODE_INVALID_CONFIG)
                self.assertEqual(cm.exception.Text, case.want_text)
                if case.capture_too:
                    with self.assertRaises(LoggerError):
                        _new_capture_logger(cfg, 0, Doubles().deps())
                else:
                    _new_capture_logger(cfg, 0, Doubles().deps())

    def test_stderr(self) -> None:
        """ "stderr" and "" write to stderr."""
        for log_file in ("stderr", ""):
            with self.subTest(log_file=log_file):
                doubles = Doubles()
                log = _new_root_logger(LoggerConfig(LogFile=log_file), doubles.deps())
                log.info("m")
                log.close()  # without a log file, does nothing
                log.info("n")
                got = [parse_text(x)["msg"] for x in lines(doubles.stderr.getvalue())]
                self.assertEqual(got, ["m", "n"])

    def test_default(self) -> None:
        """new_default_root_logger has the defaults: plain text to stderr,
        with src, at level info."""
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            log = new_default_root_logger()
            log.debug("hidden")
            log.info("shown")
        got = [parse_text(x) for x in lines(stderr.getvalue())]
        self.assertEqual([(e["lvl"], e["msg"]) for e in got], [("info", "shown")])
        self.assertEqual(set(got[0]), {"ts", "lvl", "src", "msg"})

    def test_isolated(self) -> None:
        """A tree shares nothing with the other users of logging, nor with
        another tree."""
        spy = CloseFailsHandler()
        logging.getLogger().addHandler(spy)
        logging.disable(logging.CRITICAL)
        try:
            a = capture_logger(Doubles())
            b = capture_logger(Doubles())
            b.set_level(LOG_LEVEL_DEBUG)
            a.info("a")
            a.debug("hidden")
            b.debug("b")
            self.assertEqual([e["msg"] for e in entries(a)], ["a"])
            self.assertEqual([e["msg"] for e in entries(b)], ["b"])
        finally:
            logging.disable(logging.NOTSET)
            logging.getLogger().removeHandler(spy)
        self.assertEqual(spy.entries, [])


class LogFileTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.path = os.path.join(self.dir, "app.log")

    def read(self, name: str = "app.log") -> list[dict[str, str]]:
        with open(os.path.join(self.dir, name), encoding="utf-8") as f:
            return [parse_text(line) for line in f.read().splitlines()]

    def test_write_then_close(self) -> None:
        """The log appends to the file, then writes to stderr after Close."""
        with open(self.path, "w") as f:
            f.write("before\n")
        doubles = Doubles()
        log = _new_root_logger(LoggerConfig(LogFile=self.path), doubles.deps())
        log.info("in file")
        log.close()
        log.info("on stderr")
        log.close()  # without a log file any more, does nothing
        with open(self.path) as f:
            self.assertEqual(f.readline(), "before\n")
        self.assertEqual([e.get("msg") for e in self.read()], [None, "in file"])
        self.assertEqual(parse_text(doubles.stderr.getvalue())["msg"], "on stderr")

    def test_rotation(self) -> None:
        """The file is rotated at LogFileMaxSize, with numbered backups, at
        most LogFileMaxBackupNum, taken as 1 below 1."""
        for backups, want_files in (
            (2, ["app.log", "app.log.1", "app.log.2"]),
            (0, ["app.log", "app.log.1"]),
        ):
            with self.subTest(backups=backups):
                for name in os.listdir(self.dir):
                    os.remove(os.path.join(self.dir, name))
                cfg = LoggerConfig(
                    LogFile=self.path, LogFileMaxSize=200, LogFileMaxBackupNum=backups
                )
                log = _new_root_logger(cfg, Doubles().deps())
                for i in range(20):
                    log.info("filler", {"i": i})
                log.close()
                self.assertEqual(sorted(os.listdir(self.dir)), want_files)
                for name in want_files:
                    self.assertLess(os.path.getsize(os.path.join(self.dir, name)), 200)
                self.assertEqual(self.read()[-1]["i"], "19")

    def test_no_rotation(self) -> None:
        cfg = LoggerConfig(LogFile=self.path, LogFileMaxSize=0)
        log = _new_root_logger(cfg, Doubles().deps())
        for i in range(20):
            log.info("filler", {"i": i})
        log.close()
        self.assertEqual(os.listdir(self.dir), ["app.log"])
        self.assertEqual(len(self.read()), 20)

    def test_open_fails(self) -> None:
        cases = [
            (
                "missingDir",
                os.path.join(self.dir, "missing", "app.log"),
                "No such file or directory",
            ),
            ("isDir", self.dir, "Is a directory"),
            ("nul", os.path.join(self.dir, "a\x00.log"), "embedded null byte"),
        ]
        for name, path, reason in cases:
            with self.subTest(name):
                with self.assertRaises(LoggerError) as cm:
                    _new_root_logger(LoggerConfig(LogFile=path), Doubles().deps())
                self.assertEqual(cm.exception.Code, LOGGER_ERROR_CODE_INVALID_CONFIG)
                self.assertEqual(
                    str(cm.exception),
                    "LOGGER_ERROR_CODE_INVALID_CONFIG: "
                    f"cannot open the log file {path}: {reason}",
                )

    def test_surrogate(self) -> None:
        """A lone surrogate, e.g. of a file name that is not UTF-8, is
        escaped in the file, as on stderr and in a capture."""
        log = _new_root_logger(LoggerConfig(LogFile=self.path), Doubles().deps())
        log.info("m", {"path": "a\udcffb"})
        log.close()
        with open(self.path, "rb") as f:
            self.assertIn(b"path=a\\udcffb", f.read())

    def test_close_fails(self) -> None:
        """A Close that fails still releases the file: the tree writes to
        stderr."""
        file = CloseFailsHandler()
        doubles = Doubles(file)
        cfg = LoggerConfig(LogFile=self.path, LogFileMaxSize=5, LogFileMaxBackupNum=9)
        log = _new_root_logger(cfg, doubles.deps())
        self.assertEqual(doubles.opened, [(self.path, 5, 9)])
        log.info("in file")
        with self.assertRaises(LoggerError) as cm:
            log.close()
        self.assertEqual(cm.exception.Code, LOGGER_ERROR_CODE_CLOSE_FAILED)
        self.assertEqual(
            cm.exception.Text,
            f"cannot close the log file {self.path}: Input/output error",
        )
        log.info("on stderr")
        self.assertEqual([parse_text(e)["msg"] for e in file.entries], ["in file"])
        self.assertEqual(parse_text(doubles.stderr.getvalue())["msg"], "on stderr")

    def test_close_during_capture(self) -> None:
        """After a Close during a capture, StopCapture sends the entries to
        stderr."""
        doubles = Doubles()
        log = _new_root_logger(LoggerConfig(LogFile=self.path), doubles.deps())
        log.start_capture(0)
        log.info("captured")
        log.close()
        self.assertEqual([e["msg"] for e in entries(log)], ["captured"])
        log.info("on stderr")
        self.assertEqual(self.read(), [])
        self.assertEqual(parse_text(doubles.stderr.getvalue())["msg"], "on stderr")


# ----------------------------------------------------------------------------
# Testing support


class CaptureTest(unittest.TestCase):
    def test_start_stop(self) -> None:
        """A capture takes the place of the destination, until StopCapture."""
        doubles = Doubles()
        log = _new_root_logger(LoggerConfig(), doubles.deps())
        log.info("before")
        log.start_capture(0)
        log.info("captured")
        log.set_level(LOG_LEVEL_DEBUG)  # applies at once
        log.debug("debug")
        capture = log.stop_capture()
        log.info("after")
        self.assertEqual(
            [parse_text(x)["msg"] for x in lines(capture.Output)], ["captured", "debug"]
        )
        self.assertEqual(capture.Dropped, 0)
        got = [parse_text(x)["msg"] for x in lines(doubles.stderr.getvalue())]
        self.assertEqual(got, ["before", "after"])

    def test_stop_without_capture(self) -> None:
        log = _new_root_logger(LoggerConfig(), Doubles().deps())
        self.assertEqual(log.stop_capture(), LoggerCapture(b"", 0))
        capture = capture_logger(Doubles())
        capture.stop_capture()
        self.assertEqual(capture.stop_capture(), LoggerCapture())

    def test_errors(self) -> None:
        cases: list[tuple[str, Any, LoggerErrorCode]] = [
            ("negative", -1, LOGGER_ERROR_CODE_INVALID_ARGUMENT),
            ("notInt", 1.5, LOGGER_ERROR_CODE_INVALID_ARGUMENT),
            ("active", 100, LOGGER_ERROR_CODE_CAPTURE_ACTIVE),
        ]
        for name, max_size, want in cases:
            with self.subTest(name):
                log = capture_logger(Doubles())
                log.info("kept")
                with self.assertRaises(LoggerError) as cm:
                    log.child_logger("c").start_capture(max_size)
                self.assertEqual(cm.exception.Code, want)
                # The capture goes on unchanged.
                self.assertEqual([e["msg"] for e in entries(log)], ["kept"])

    def test_new_capture_logger_errors(self) -> None:
        with self.assertRaises(LoggerError) as cm:
            _new_capture_logger(LoggerConfig(), -1, Doubles().deps())
        self.assertEqual(cm.exception.Code, LOGGER_ERROR_CODE_INVALID_ARGUMENT)

    def test_ignores_log_file(self) -> None:
        """NewCaptureLogger opens no log file, and writes to stderr after
        StopCapture."""
        doubles = Doubles()
        cfg = LoggerConfig(LogFile="/missing/dir/app.log", LogFileMaxSize=-1)
        log = _new_capture_logger(cfg, 0, doubles.deps())
        log.stop_capture()
        log.info("m")
        self.assertEqual(parse_text(doubles.stderr.getvalue())["msg"], "m")

    def test_max_size(self) -> None:
        """Once an entry does not fit, it and every later one are dropped."""
        log = capture_logger(Doubles(), DisableSrcFile=True)
        log.info("x")
        size = len(log.stop_capture().Output)
        for max_size, want_lines in ((size * 3, 3), (size * 3 - 1, 2), (size - 1, 0)):
            with self.subTest(max_size=max_size):
                log.start_capture(max_size)
                log.info("x")
                log.info("x")
                log.info("x")
                log.info("much longer than the others")
                log.info("x")
                capture = log.stop_capture()
                self.assertEqual(len(lines(capture.Output)), want_lines)
                self.assertEqual(capture.Dropped, 5 - want_lines)
                self.assertTrue(capture.Output.endswith(b"\n") or not capture.Output)

    def test_concurrent(self) -> None:
        """The entries of concurrent calls never interleave."""
        log = capture_logger(Doubles())
        n, m = 8, 200

        def write(i: int) -> None:
            child = log.child_logger(f"t{i}")
            for j in range(m):
                child.info("m", {"j": j, "pad": "x" * 100})

        run_threads(n, write)
        got = entries(log)
        self.assertEqual(len(got), n * m)
        for i in range(n):
            js = [int(e["j"]) for e in got if e["comp"] == f"t{i}"]
            self.assertEqual(js, list(range(m)))
        self.assertTrue(all(e["pad"] == "x" * 100 and e["lvl"] == "info" for e in got))


if __name__ == "__main__":
    unittest.main()
