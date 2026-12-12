"""Test doubles of the outside world of a tree, and helpers to read its
entries."""

import errno
import io
import json
import logging
import re
import threading
from typing import Any

from loggerx._internal.logger import _Deps

# A field of a plain text entry: key=value, the value maybe a JSON string.
_FIELD = re.compile(r'(\S+?)=("(?:[^"\\]|\\.)*"|\S*)')


def parse_text(line: str) -> dict[str, str]:
    """Returns the fields of a plain text entry, by key, unquoted."""
    return {
        k: json.loads(v) if v.startswith('"') else v for k, v in _FIELD.findall(line)
    }


def lines(output: bytes | str) -> list[str]:
    """Returns the lines of `output`, each an entry."""
    text = output.decode() if isinstance(output, bytes) else output
    return text.splitlines()


class SpyExit:
    """Records the status of each call of the exit dependency, instead of
    exiting."""

    def __init__(self) -> None:
        self.codes: list[int] = []

    def __call__(self, code: int) -> None:
        self.codes.append(code)


class FlushSpyStream(io.StringIO):
    """A fake stderr that counts its flushes."""

    def __init__(self) -> None:
        super().__init__()
        self.flushes = 0

    def flush(self) -> None:
        self.flushes += 1


class BrokenStream(io.StringIO):
    """A fake stderr whose reader is gone: writing and flushing fail."""

    def write(self, s: str) -> int:
        raise BrokenPipeError(errno.EPIPE, "Broken pipe")

    def flush(self) -> None:
        raise BrokenPipeError(errno.EPIPE, "Broken pipe")


class CloseFailsHandler(logging.Handler):
    """A log file whose close fails, as when the data cannot be written to
    the disk; it records the entries it is given."""

    def __init__(self) -> None:
        super().__init__()
        self.entries: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.entries.append(self.format(record))

    def close(self) -> None:
        super().close()
        raise OSError(errno.EIO, "Input/output error")


class Doubles:
    """The doubles of one test: a fake stderr, a spy of exit, and the log
    file that open_file gives, if any."""

    def __init__(self, file: logging.Handler | None = None) -> None:
        self.stderr = FlushSpyStream()
        self.exit = SpyExit()
        self.file = file
        self.opened: list[tuple[str, int, int]] = []

    def _open_file(self, path: str, max_size: int, max_backups: int) -> Any:
        self.opened.append((path, max_size, max_backups))
        assert self.file is not None
        return self.file

    def deps(self) -> _Deps:
        """Returns the deps of a tree, with the real open_file unless the
        doubles have a file."""
        if self.file is None:
            return _Deps(stderr=lambda: self.stderr, exit=self.exit)
        return _Deps(
            stderr=lambda: self.stderr, exit=self.exit, open_file=self._open_file
        )


def run_threads(n: int, target: Any) -> None:
    """Runs `target(i)` in `n` threads, started together, and waits for
    them."""
    start = threading.Barrier(n)

    def run(i: int) -> None:
        start.wait()
        target(i)

    threads = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
