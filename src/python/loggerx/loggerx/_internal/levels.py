"""The levels of the log, and their mapping onto the levels of `logging`.

See Enumerations in specs/user-api.md.
"""

import enum
import logging


class LogLevel(enum.IntEnum):
    """A level of the log, from the most to the least severe, numbered from
    0, with its name in `log_level_name`.

    An entry is written if its level is at least as severe as the level of
    its tree, i.e. if its value is lower or equal. Each level maps onto a
    level of `logging`, whose numbers grow with the severity: `trace` is
    below `logging.DEBUG`, and `panic` above `logging.CRITICAL`. See
    Enumerations in specs/user-api.md.
    """

    LOG_LEVEL_PANIC = 0
    LOG_LEVEL_FATAL = 1
    LOG_LEVEL_ERROR = 2
    LOG_LEVEL_WARNING = 3
    LOG_LEVEL_INFO = 4
    LOG_LEVEL_DEBUG = 5
    LOG_LEVEL_TRACE = 6


# The levels, as module constants bound to the members; see Names in
# specs/user-api.md.
LOG_LEVEL_PANIC = LogLevel.LOG_LEVEL_PANIC
LOG_LEVEL_FATAL = LogLevel.LOG_LEVEL_FATAL
LOG_LEVEL_ERROR = LogLevel.LOG_LEVEL_ERROR
LOG_LEVEL_WARNING = LogLevel.LOG_LEVEL_WARNING
LOG_LEVEL_INFO = LogLevel.LOG_LEVEL_INFO
LOG_LEVEL_DEBUG = LogLevel.LOG_LEVEL_DEBUG
LOG_LEVEL_TRACE = LogLevel.LOG_LEVEL_TRACE

log_level_name: tuple[str, ...] = (
    "panic",
    "fatal",
    "error",
    "warning",
    "info",
    "debug",
    "trace",
)
"""The names of the levels, indexed by `LogLevel`: the names of the `lvl`
field and of the `log_level` configuration key; see Enumerations in
specs/user-api.md."""

# The numbers of the levels in `logging`, indexed by LogLevel. trace and
# panic, which `logging` lacks, go below DEBUG and above CRITICAL. The
# names are not registered with logging.addLevelName, which is global: the
# formatters write lvl from LIB_LEVEL_NAME.
LIB_LEVEL: tuple[int, ...] = (
    logging.CRITICAL + 10,
    logging.CRITICAL,
    logging.ERROR,
    logging.WARNING,
    logging.INFO,
    logging.DEBUG,
    logging.DEBUG - 5,
)

# The name of each level of LIB_LEVEL, by its number in `logging`.
LIB_LEVEL_NAME: dict[int, str] = dict(zip(LIB_LEVEL, log_level_name, strict=True))


def as_level(value: object) -> LogLevel | None:
    """Returns `value` as a `LogLevel`, or None if it is not one.

    An int of the range of `LogLevel` is one, but a bool, which Python
    counts as an int, is not.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    try:
        return LogLevel(value)
    except ValueError:
        return None
