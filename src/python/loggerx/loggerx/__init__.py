"""A structured logger: key=value or JSON entries, child loggers named after
their component, and a size-rotated log file. It is built on the standard
`logging` package, with no other dependency, and has the same API,
configuration and entries as its Go and C++ versions; see the User API,
specs/user-api.md. It needs Python 3.12 or later.

### Quick Start

The program creates one root logger at startup, logs through child loggers
of it, and closes it at exit:

```python
import sys

import loggerx

cfg = loggerx.new_logger_config()
cfg.LogFile = "/var/log/myapp.log"
cfg.LogLevel = loggerx.LOG_LEVEL_DEBUG
try:
    root = loggerx.new_root_logger(cfg)
except loggerx.LoggerError as err:
    print(err, file=sys.stderr)  # no log to write to
    sys.exit(1)

log = root.child_logger("myapp")
log.info("started", {"version": "1.2.0"})

db = log.child_logger("+db")  # comp=myapp.db
db.debug("connected", {"host": "db-1", "port": 5432})

root.close()  # at exit
```

A program that needs no configuration creates its root with
`new_default_root_logger`, which raises no `LoggerError`:

```python
root = loggerx.new_default_root_logger()  # plain text to stderr
```

### Log Entries

Each entry is one line, key=value plain text by default, or a JSON object
if `LoggerConfig.UseJSON` is set:

```text
ts=2026-12-05T11:11:12.345+01:00 lvl=error comp=myapp.http src=client.py:412 msg="request failed" attempt=3 status=503
{"ts":"2026-12-05T11:11:12.345+01:00","lvl":"error","comp":"myapp.http","src":"client.py:412","msg":"request failed","attempt":3,"status":503}
```

The fields are, in this order in both formats:

- `ts`, the local time, with the milliseconds and the offset from UTC;
- `lvl`, the name of the level, from `log_level_name`;
- `comp`, the component of the logger, unless it is empty;
- `src`, the file:line of the call, unless `LoggerConfig.DisableSrcFile` is
  set;
- `msg`, the message, written `msg=""` in plain text if it is empty;
- the keys of `extra`, the optional dict argument of the level methods,
  sorted.

An `extra` key equal to one of the keys above is prefixed with `extra.`,
e.g. `extra.msg`, or again, e.g. `extra.extra.msg`, if `extra` holds that
key already, so that no value replaces another. Use only letters, digits,
`_`, `.` and `-` in the `extra` keys: they are written unchecked.

Strings, numbers and booleans are written as such, and `None` as `null`.
Lists, tuples and dicts are written as their JSON encoding in JSON, if they
have one, and any other value, e.g. an exception or a `datetime.timedelta`,
as `str(value)`, as lists and dicts are in plain text. Plain text quotes a
value that is empty, or has a space, a `"`, a `=` or a control character,
as a JSON string, so that an entry never spans two lines.

### Levels

`LogLevel` runs from `LOG_LEVEL_PANIC`, the most severe, to
`LOG_LEVEL_TRACE`. An entry is written if its level is at least as severe
as the level of the logger's tree. A disabled entry costs a check of the
level, `logging.Logger.isEnabledFor`, before anything is formatted, so that
`debug` and `trace` calls can stay in the code. `fatal` flushes the log,
then exits the process with status 1, through `os._exit`, and `panic`
raises `RuntimeError(msg)`, after writing their entry.

### Child Loggers And Trees

`Logger.child_logger` returns a logger that shares everything with its
parent but its component: `"+name"` appends `name` to the parent's
component, and any other value replaces it. A root and the loggers created
from it form a tree, which shares the level, the format and the
destination. `set_level`, `close`, `start_capture` and `stop_capture` act
on the whole tree, through any of its loggers. Two trees share nothing, not
even with the program's own `logging` loggers: `logging.basicConfig` or
`logging.disable` does not change them.

A library that logs takes a `Logger` from its user, e.g. as an argument of
its constructor, rather than creating a root of its own, and gives each of
its components a `"+component"` child of it. When it is given `None`, it
does not log.

### Configuration

`new_logger_config` returns the defaults, `LoggerConfig()`: plain text to
stderr, at `LOG_LEVEL_INFO`. `new_default_root_logger` creates a root with
them.

`new_logger_config_from_map` reads a section of the application's
configuration file, which the application parses with the YAML or JSON
parser of its choice; the package reads no file. The keys are `use_json`,
`log_level`, `disable_src_file`, `log_file`, `log_file_max_size` and
`log_file_max_backup_num`, and a missing key, or one whose value is `None`,
keeps its default. docs/logger-config-reference.yaml documents the section:

```yaml
logger_config:
  log_level: debug
  log_file: /var/log/myapp.log
  log_file_max_size: 10MB
```

A size is a number, then an optional unit, `B`, `KB`, `MB` or `GB`, binary
and in any case, e.g. `"10MB"` or `"1.5KB"`, or an integer number of bytes.

### Log File

`LoggerConfig.LogFile` is `"stderr"`, or `""`, or the path of a file that
the log appends to, in UTF-8, and creates if missing; its directory must
exist. A `logging.handlers.RotatingFileHandler` writes it: the file is
rotated before an entry would make it reach `LogFileMaxSize` bytes, with
the size of the entry counted in characters, keeping `LogFileMaxBackupNum`
older files, from `app.log.1`, the newest, to `app.log.N`. A
`LogFileMaxSize` of 0 disables the rotation. An entry larger than the size
is written alone in a new file.

A log file is written by a single tree: the package does not detect two
trees writing the same file.

### Testing

The tests of code that logs check what it logs through a capture, held in
memory in place of the destination of a tree:

- `new_capture_logger` creates a root whose entries go to a capture from
  the start, for a test that gives the logger to the code under test;
- `Logger.start_capture` swaps the destination of an existing tree, for a
  test of code that uses the logger of the application.

`Logger.stop_capture` ends the capture, and returns a `LoggerCapture`.
Check its fields, e.g. `lvl=warning`, rather than whole lines:

```python
log = loggerx.new_capture_logger(loggerx.new_logger_config(), 0)
greeter = Greeter(log.child_logger("greeter"))
greeter.greet("")
capture = log.stop_capture()
assert "lvl=warning" in capture.Output.decode().split()
```

### Errors

The functions and methods raise `LoggerError` in place of returning an
error. Tell the errors apart by its `Code`, a `LoggerErrorCode`. `str(err)`
is `"<Code>: <Text>"`, e.g.
`LOGGER_ERROR_CODE_INVALID_CONFIG: log_level: unknown level "verbose"`.

### Concurrency

Every method may be called from any thread, and the entries of concurrent
calls never interleave. The package writes every enabled entry, with no
rate limiting, and calls neither `fatal` nor `panic` itself.
"""

from ._internal import (
    LOG_LEVEL_DEBUG,
    LOG_LEVEL_ERROR,
    LOG_LEVEL_FATAL,
    LOG_LEVEL_INFO,
    LOG_LEVEL_PANIC,
    LOG_LEVEL_TRACE,
    LOG_LEVEL_WARNING,
    LOGGER_ERROR_CODE_CAPTURE_ACTIVE,
    LOGGER_ERROR_CODE_CLOSE_FAILED,
    LOGGER_ERROR_CODE_INVALID_ARGUMENT,
    LOGGER_ERROR_CODE_INVALID_CONFIG,
    Logger,
    LoggerCapture,
    LoggerConfig,
    LoggerError,
    LoggerErrorCode,
    LogLevel,
    log_level_name,
    new_capture_logger,
    new_default_root_logger,
    new_logger_config,
    new_logger_config_from_map,
    new_root_logger,
)

__all__ = [
    "LOGGER_ERROR_CODE_CAPTURE_ACTIVE",
    "LOGGER_ERROR_CODE_CLOSE_FAILED",
    "LOGGER_ERROR_CODE_INVALID_ARGUMENT",
    "LOGGER_ERROR_CODE_INVALID_CONFIG",
    "LOG_LEVEL_DEBUG",
    "LOG_LEVEL_ERROR",
    "LOG_LEVEL_FATAL",
    "LOG_LEVEL_INFO",
    "LOG_LEVEL_PANIC",
    "LOG_LEVEL_TRACE",
    "LOG_LEVEL_WARNING",
    "LogLevel",
    "Logger",
    "LoggerCapture",
    "LoggerConfig",
    "LoggerError",
    "LoggerErrorCode",
    "log_level_name",
    "new_capture_logger",
    "new_default_root_logger",
    "new_logger_config",
    "new_logger_config_from_map",
    "new_root_logger",
]
