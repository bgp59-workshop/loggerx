"""The configuration of the log, and its conversion from a map.

See LoggerConfig and NewLoggerConfigFromMap in specs/user-api.md.
"""

import json
import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from .errors import LOGGER_ERROR_CODE_INVALID_CONFIG, LoggerError
from .levels import LOG_LEVEL_INFO, LogLevel, log_level_name

STDERR_LOG_FILE = "stderr"
"""The value of `LoggerConfig.LogFile` that stands for stderr, as "" does."""

# The bounds of LoggerConfig.LogFileMaxBackupNum; see Log File in
# specs/user-api.md.
MIN_BACKUP_NUM = 1
MAX_BACKUP_NUM = 200000


@dataclass
class LoggerConfig:
    """The configuration of the log, whose field defaults are the defaults.

    Python does not check the types of the fields: `new_root_logger` does.
    See LoggerConfig in specs/user-api.md.
    """

    UseJSON: bool = False
    """Writes JSON entries rather than key=value plain text."""

    # A string: from Python 3.14, an annotation in a class body sees the
    # class's names, and LogLevel would be the default of the field there.
    LogLevel: "LogLevel" = LOG_LEVEL_INFO
    """The least severe level written."""

    DisableSrcFile: bool = False
    """Leaves out the `src` field."""

    LogFile: str = STDERR_LOG_FILE
    """`"stderr"`, `""` for stderr too, or the path of the log file."""

    LogFileMaxSize: int = 10 * 1024 * 1024
    """The size, in bytes, at which the log file is rotated, the `maxBytes`
    of `logging.handlers.RotatingFileHandler`; 0 disables the rotation."""

    LogFileMaxBackupNum: int = 1
    """The number of older log files kept, the `backupCount` of
    `RotatingFileHandler`, taken into [1, 200000]."""


def new_logger_config() -> LoggerConfig:
    """Returns a configuration with all the defaults: `LoggerConfig()`.

    See LoggerConfig in specs/user-api.md.
    """
    return LoggerConfig()


def clamp_backup_num(n: int) -> int:
    """Takes `n` into the range of `LoggerConfig.LogFileMaxBackupNum`."""
    return max(min(n, MAX_BACKUP_NUM), MIN_BACKUP_NUM)


# ----------------------------------------------------------------------------
# Conversions; see Conversions in specs/user-api.md. Each one returns the
# converted value, or raises _Problem.


class _Problem(Exception):
    """The problem of a value that cannot be converted."""


def _show(value: object) -> str:
    """Returns `value` as a problem shows it: a string in double quotes, as
    the User API's examples write it, anything else as its repr."""
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return repr(value)


def _want(what: str, value: object) -> _Problem:
    return _Problem(f"want {what}, got {_show(value)}")


def _to_bool(value: object) -> bool:
    if not isinstance(value, bool):
        raise _want("a bool", value)
    return value


def _to_str(value: object) -> str:
    if not isinstance(value, str):
        raise _want("a string", value)
    return value


def _to_level(value: object) -> LogLevel:
    name = _to_str(value).lower()
    if name not in log_level_name:
        raise _Problem(f"unknown level {_show(value)}")
    return LogLevel(log_level_name.index(name))


def integer(value: object) -> int | None:
    """Returns `value` as an int if it is an integer: an int, or a float
    with an integral value, as JSON parsers give every number; a bool is
    not an integer."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    return None


def _to_backup_num(value: object) -> int:
    n = integer(value)
    if n is None:
        raise _want("an integer", value)
    return clamp_backup_num(n)


def _to_size(value: object) -> int:
    if isinstance(value, str):
        size = parse_size(value)
        if size is None:
            raise _Problem(f"invalid size {_show(value)}")
        return size
    n = integer(value)
    if n is None:
        raise _want("an integer or a size", value)
    return n


# The conversion and the LoggerConfig field of each key.
_KEYS: dict[str, tuple[Callable[[object], object], str]] = {
    "use_json": (_to_bool, "UseJSON"),
    "log_level": (_to_level, "LogLevel"),
    "disable_src_file": (_to_bool, "DisableSrcFile"),
    "log_file": (_to_str, "LogFile"),
    "log_file_max_size": (_to_size, "LogFileMaxSize"),
    "log_file_max_backup_num": (_to_backup_num, "LogFileMaxBackupNum"),
}


def new_logger_config_from_map(m: Mapping[str, object] | None) -> LoggerConfig:
    """Returns the configuration that `m` describes: a section of a
    configuration file that the caller has parsed into dicts and scalars,
    e.g. with `json` or a YAML parser.

    The keys of `m` are those of docs/logger-config-reference.yaml, matched
    with their case. A missing key, or one whose value is `None`, keeps its
    default, and `None` or an empty `m` gives the defaults. The values are
    converted as follows:

    - `use_json`, `disable_src_file`: a bool;
    - `log_level`: a string, the name of a level in any case, e.g. `"INFO"`;
    - `log_file`: a string;
    - `log_file_max_size`: an integer number of bytes, or a size string,
      e.g. `"10MB"` or `"1.5KB"`;
    - `log_file_max_backup_num`: an integer, taken into [1, 200000].

    An integer is an int, or a float with an integral value, as JSON
    parsers may give a number; a bool is not an integer.

    Raises `LoggerError` with `LOGGER_ERROR_CODE_INVALID_CONFIG` for an
    unknown key or a value that cannot be converted, whose `Text` lists
    every problem, in ascending order of the keys, joined by `"; "`. A value
    out of range, e.g. a negative size, is reported by `new_root_logger`.
    See NewLoggerConfigFromMap in specs/user-api.md.
    """
    cfg = LoggerConfig()
    if m is None:
        return cfg
    if not isinstance(m, Mapping):
        # e.g. a section that a configuration file gives as a scalar.
        raise LoggerError(LOGGER_ERROR_CODE_INVALID_CONFIG, str(_want("a map", m)))
    problems = []
    # str: the keys of a YAML map may be of mixed types.
    for key in sorted(m, key=str):
        value = m[key]
        if value is None:
            continue
        if key not in _KEYS:
            problems.append(f"unknown key {key}")
            continue
        convert, field = _KEYS[key]
        try:
            setattr(cfg, field, convert(value))
        except _Problem as problem:
            problems.append(f"{key}: {problem}")
    if problems:
        raise LoggerError(LOGGER_ERROR_CODE_INVALID_CONFIG, "; ".join(problems))
    return cfg


# ----------------------------------------------------------------------------
# Size format; see Size Format in specs/user-api.md.

# A number without a sign or an exponent, then an optional unit. ASCII: \d
# would match other digits too.
_SIZE = re.compile(r"([0-9]+\.?[0-9]*|\.[0-9]+)(b|kb|mb|gb)?", re.ASCII | re.IGNORECASE)

_UNIT_BYTES = {None: 1, "b": 1, "kb": 1 << 10, "mb": 1 << 20, "gb": 1 << 30}


def parse_size(s: str) -> int | None:
    """Returns the bytes of `s`, in size format, rounded down, or None if
    `s` is not in size format.

    The number is a Decimal, so that the size is exact, however large.
    """
    match = _SIZE.fullmatch(s)
    if match is None:
        return None
    number, unit = match.groups()
    return int(Decimal(number) * _UNIT_BYTES[unit and unit.lower()])
