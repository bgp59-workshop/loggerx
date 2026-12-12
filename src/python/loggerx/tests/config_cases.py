"""The test cases of test_config.py."""

from dataclasses import dataclass, replace
from typing import Any

from loggerx._internal.config import LoggerConfig
from loggerx._internal.levels import LOG_LEVEL_DEBUG


@dataclass
class ConfigFromMapCase:
    name: str
    desc: str
    m: Any
    want: LoggerConfig | None = None
    want_err: str = ""


def _with(**changes: Any) -> LoggerConfig:
    """Returns the defaults, with `changes`."""
    return replace(LoggerConfig(), **changes)


CONFIG_FROM_MAP_CASES = [
    ConfigFromMapCase(
        name="noneMap",
        desc="None, e.g. a missing section, gives the defaults",
        m=None,
        want=LoggerConfig(),
    ),
    ConfigFromMapCase(
        name="emptyMap",
        desc="an empty map gives the defaults",
        m={},
        want=LoggerConfig(),
    ),
    ConfigFromMapCase(
        name="noneValues",
        desc="a None value, e.g. left empty in YAML, keeps the default",
        m={"use_json": None, "log_level": None, "log_file_max_size": None},
        want=LoggerConfig(),
    ),
    ConfigFromMapCase(
        name="allKeys",
        desc="every key, as a YAML parser gives them",
        m={
            "use_json": True,
            "log_level": "DEBUG",
            "disable_src_file": True,
            "log_file": "/tmp/app.log",
            "log_file_max_size": "1.5KB",
            "log_file_max_backup_num": 3,
        },
        want=LoggerConfig(
            UseJSON=True,
            LogLevel=LOG_LEVEL_DEBUG,
            DisableSrcFile=True,
            LogFile="/tmp/app.log",
            LogFileMaxSize=1536,
            LogFileMaxBackupNum=3,
        ),
    ),
    ConfigFromMapCase(
        name="jsonNumbers",
        desc="integers as floats, as JSON parsers may give them",
        m={"log_file_max_size": 2048.0, "log_file_max_backup_num": 5.0},
        want=_with(LogFileMaxSize=2048, LogFileMaxBackupNum=5),
    ),
    ConfigFromMapCase(
        name="negativeSizeKept",
        desc="a negative size is converted: new_root_logger reports it",
        m={"log_file_max_size": -1},
        want=_with(LogFileMaxSize=-1),
    ),
    ConfigFromMapCase(
        name="backupNumClampedLow",
        desc="a backup number below 1 is taken as 1",
        m={"log_file_max_backup_num": 0},
        want=_with(LogFileMaxBackupNum=1),
    ),
    ConfigFromMapCase(
        name="backupNumClampedHigh",
        desc="a backup number above 200000 is taken as 200000",
        m={"log_file_max_backup_num": 10**30},
        want=_with(LogFileMaxBackupNum=200000),
    ),
    ConfigFromMapCase(
        name="unknownKeyNone",
        desc="an unknown key with a None value is ignored, as a missing one",
        m={"log_path": None},
        want=LoggerConfig(),
    ),
    ConfigFromMapCase(
        name="unknownLevelAndKey",
        desc="the example of the spec: every problem, sorted by key",
        m={"log_path": "x", "log_level": "verbose"},
        want_err='log_level: unknown level "verbose"; unknown key log_path',
    ),
    ConfigFromMapCase(
        name="keyCase",
        desc="the keys are matched with their case",
        m={"Use_JSON": True},
        want_err="unknown key Use_JSON",
    ),
    ConfigFromMapCase(
        name="mixedKeyTypes",
        desc="keys of other types, as YAML may give them, are unknown keys",
        m={1: "a", "use_json": True},
        want_err="unknown key 1",
    ),
    ConfigFromMapCase(
        name="wrongTypes",
        desc="a value of the wrong type, for every key",
        m={
            "use_json": "yes",
            "disable_src_file": 1,
            "log_level": 4,
            "log_file": 3,
            "log_file_max_size": True,
            "log_file_max_backup_num": 1.5,
        },
        want_err=(
            "disable_src_file: want a bool, got 1; "
            "log_file: want a string, got 3; "
            "log_file_max_backup_num: want an integer, got 1.5; "
            "log_file_max_size: want an integer or a size, got True; "
            "log_level: want a string, got 4; "
            'use_json: want a bool, got "yes"'
        ),
    ),
    ConfigFromMapCase(
        name="boolNotInteger",
        desc="a bool is not an integer, although Python counts it as an int",
        m={"log_file_max_backup_num": False},
        want_err="log_file_max_backup_num: want an integer, got False",
    ),
    ConfigFromMapCase(
        name="nonFiniteNotInteger",
        desc="an infinite float is not an integer",
        m={"log_file_max_size": float("inf")},
        want_err="log_file_max_size: want an integer or a size, got inf",
    ),
    ConfigFromMapCase(
        name="invalidSize",
        desc="a string that is not in size format",
        m={"log_file_max_size": "10 MB"},
        want_err='log_file_max_size: invalid size "10 MB"',
    ),
    ConfigFromMapCase(
        name="notMap",
        desc="a section that is not a map, e.g. a scalar in YAML",
        m="info",
        want_err='want a map, got "info"',
    ),
]


# (s, want): want is None for a string not in size format.
PARSE_SIZE_CASES: list[tuple[str, int | None]] = [
    ("512", 512),
    ("512B", 512),
    ("10MB", 10485760),
    ("10mb", 10485760),
    ("1.5KB", 1536),
    (".5kB", 512),
    ("10.", 10),
    ("1GB", 1073741824),
    ("0.1KB", 102),
    ("0", 0),
    ("99999999999999GB", 99999999999999 * 2**30),
    ("", None),
    ("MB", None),
    (".", None),
    ("10 MB", None),
    ("-1", None),
    ("+1", None),
    ("1e3", None),
    ("1.2.3", None),
    ("10TB", None),
    ("1KBB", None),
    ("١٢", None),  # Arabic-Indic digits: \d would match them
]
