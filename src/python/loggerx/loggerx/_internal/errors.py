"""The errors of the package; see Errors in specs/user-api.md."""

import enum


class LoggerErrorCode(enum.IntEnum):
    """Tells the errors of the package apart, as the `Code` of a
    `LoggerError`:

    - `LOGGER_ERROR_CODE_INVALID_CONFIG`: a value of a `LoggerConfig` is
      invalid, or the log file cannot be opened; in
      `new_logger_config_from_map`, a key is unknown, or a value cannot be
      converted;
    - `LOGGER_ERROR_CODE_CLOSE_FAILED`: closing the log file failed;
    - `LOGGER_ERROR_CODE_CAPTURE_ACTIVE`: `start_capture` was called while
      the tree has a capture;
    - `LOGGER_ERROR_CODE_INVALID_ARGUMENT`: a negative `max_size`, or a
      level that is not a `LogLevel` in `set_level`.

    The members are named as the User API writes the codes, and `str(err)`
    writes a code by its member's name. See Errors in specs/user-api.md.
    """

    LOGGER_ERROR_CODE_INVALID_CONFIG = 0
    LOGGER_ERROR_CODE_CLOSE_FAILED = 1
    LOGGER_ERROR_CODE_CAPTURE_ACTIVE = 2
    LOGGER_ERROR_CODE_INVALID_ARGUMENT = 3


# The error codes, as module constants bound to the members; see Names in
# specs/user-api.md.
LOGGER_ERROR_CODE_INVALID_CONFIG = LoggerErrorCode.LOGGER_ERROR_CODE_INVALID_CONFIG
LOGGER_ERROR_CODE_CLOSE_FAILED = LoggerErrorCode.LOGGER_ERROR_CODE_CLOSE_FAILED
LOGGER_ERROR_CODE_CAPTURE_ACTIVE = LoggerErrorCode.LOGGER_ERROR_CODE_CAPTURE_ACTIVE
LOGGER_ERROR_CODE_INVALID_ARGUMENT = LoggerErrorCode.LOGGER_ERROR_CODE_INVALID_ARGUMENT


class LoggerError(Exception):
    """An error of the package, raised in place of the `err` that the User
    API returns. See Errors, and Results and Errors, in specs/user-api.md.
    """

    def __init__(self, code: LoggerErrorCode, text: str) -> None:
        """Returns an error of `code`, described by `text`."""
        super().__init__(code, text)
        self._code = code
        self._text = text

    @property
    def Code(self) -> LoggerErrorCode:
        """The error code."""
        return self._code

    @property
    def Text(self) -> str:
        """A description of the problem."""
        return self._text

    def __str__(self) -> str:
        """Returns `"<Code>: <Text>"`, the `Error()` of the User API, e.g.
        `LOGGER_ERROR_CODE_CLOSE_FAILED: cannot close the log file ...`."""
        return f"{self._code.name}: {self._text}"
