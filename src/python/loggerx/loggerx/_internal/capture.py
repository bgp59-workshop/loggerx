"""The capture of the entries of a tree; see Testing Support in
specs/user-api.md."""

from dataclasses import dataclass


@dataclass
class LoggerCapture:
    """What a capture holds when it ends; see Testing Support in
    specs/user-api.md."""

    Output: bytes = b""
    """The entries captured, whole, one per line, in the order they were
    written. It belongs to the caller."""

    Dropped: int = 0
    """The number of entries that did not fit in the capture's maximum
    size."""


class CaptureBuffer:
    """The destination of a tree during a capture.

    It is not thread-safe: the tree's handler calls it under its lock.
    """

    def __init__(self, max_size: int) -> None:
        """`max_size` is in bytes, 0 for no limit."""
        self._max_size = max_size
        self._buf = bytearray()
        self._dropped = 0

    def write(self, entry: bytes) -> None:
        """Appends `entry`, a whole line, unless it does not fit in the
        maximum size, or an earlier entry did not, so that the output is
        the start of the log."""
        if self._dropped or (
            self._max_size and len(self._buf) + len(entry) > self._max_size
        ):
            self._dropped += 1
        else:
            self._buf += entry

    def capture(self) -> LoggerCapture:
        """Returns what the buffer holds, as a copy."""
        return LoggerCapture(Output=bytes(self._buf), Dropped=self._dropped)
