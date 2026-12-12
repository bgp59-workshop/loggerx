# loggerx User API

<!-- TOC tocDepth:2..4 chapterDepth:2..6 -->

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Conventions](#conventions)
- [Log Entries](#log-entries)
  - [Fields](#fields)
  - [Values](#values)
  - [Formats](#formats)
- [Logger](#logger)
  - [Child Loggers](#child-loggers)
- [NewRootLogger](#newrootlogger)
- [NewDefaultRootLogger](#newdefaultrootlogger)
- [LoggerConfig](#loggerconfig)
  - [Log File](#log-file)
- [NewLoggerConfigFromMap](#newloggerconfigfrommap)
  - [Conversions](#conversions)
  - [Size Format](#size-format)
- [Testing Support](#testing-support)
- [Enumerations](#enumerations)
- [Errors](#errors)
- [Language Mapping](#language-mapping)
  - [Names](#names)
  - [Results and Errors](#results-and-errors)
  - [Extra](#extra)
- [Design Decisions](#design-decisions)

<!-- /TOC -->

## Overview

This document is the contract between the user's code and each language's
implementation of the package.

`loggerx` is a structured logger with the same API, the same configuration
and similar entries in Go, Python and C++. Each language builds it on a
logging library; see [Design Decisions](#design-decisions):

| Language | Library |
| -------- | ------- |
| Go | [logrus](https://github.com/sirupsen/logrus), with [lumberjack](https://github.com/natefinch/lumberjack) for the rotation |
| Python | the standard `logging` package, with `logging.handlers.RotatingFileHandler` |
| C++ | [spdlog](https://github.com/gabime/spdlog) |

The user's code creates a root logger with [`NewRootLogger`](#newrootlogger),
or with [`NewDefaultRootLogger`](#newdefaultrootlogger) if the defaults suit
it, and logs through [child loggers](#child-loggers) of it, each named after
its component, e.g. `myapp` or `myapp.db`, so that every entry tells where it
comes from.

## Quick Start

In generic pseudo-code; see [Language Mapping](#language-mapping) for each
language:

```text
cfg = NewLoggerConfig()
cfg.LogFile = "/var/log/myapp.log"
cfg.LogLevel = LOG_LEVEL_DEBUG
root, err = NewRootLogger(cfg)
if err is not nil:
    print err to stderr, and exit with status 1            # no log to write to

log = root.ChildLogger("myapp")
log.Info("started", {"version": "1.2.0"})

db = log.ChildLogger("+db")                                # comp=myapp.db
db.Debug("connected", {"host": "db-1", "port": 5432})

client = somelib.NewClient(root.ChildLogger("somelib"))    # comp=somelib

root.Close()                                               # at exit
```

A program that needs no configuration replaces the lines up to the first
blank one with `root = NewDefaultRootLogger()`; see
[`NewDefaultRootLogger`](#newdefaultrootlogger).

## Conventions

- A signature is written `Name(arg Type, ...) -> (result Type, err *LoggerError)`.
  When there is a single result, the parentheses are dropped:
  `Close() -> err *LoggerError`.
- `*T` is a pointer to `T`, `any` is a value of any type, and `err` is a
  pointer to a [`LoggerError`](#errors), `nil` on success.
- `[extra map of string to any]` is the optional last argument of the level
  methods; see [Extra](#extra) for each language.
- Pseudo-code blocks are marked `text`. They show logic, not syntax.
- Enumeration values, error codes included, are plain constants in
  UPPER_SNAKE_CASE, prefixed by their enumeration's name, e.g.
  `LOG_LEVEL_INFO` of `LogLevel`.
- The exportable names, i.e. the names the user's code can use, are exactly
  those of this document. Each language translates them, and the results
  and errors, as described in [Language Mapping](#language-mapping).

## Log Entries

The entries are structured: `key=value` fields in plain text, or JSON
objects, one per line. Every language writes the same fields; see
[Formats](#formats) for how they differ.

### Fields

| Key | Value | Present |
| --- | ----- | ------- |
| `ts` | The time of the entry, in the local time zone, with the milliseconds and the offset from UTC, e.g. `2026-12-05T11:11:12.345+01:00`. | always |
| `lvl` | The name of the entry's level, from [`LogLevelName`](#enumerations), e.g. `info`. | always |
| `comp` | The logger's component, e.g. `myapp.db`; see [Child Loggers](#child-loggers). | if the component is not empty |
| `src` | `<file>:<line>` of the call to the level method, with `<file>` the base name of the source file, e.g. `client.go:412`. | unless `LoggerConfig.DisableSrcFile` |
| `msg` | The `msg` argument. | always, except an empty `msg` in plain text, in Go; see [Formats](#formats) |

The fields of `extra` follow, one per key. Use only letters, digits, `_`,
`.` and `-` in its keys: the keys are written unchecked, and another
character, e.g. a space or `=`, can make a plain text line ambiguous.

These may differ from one language to the other, and are not part of the
contract:

- the exact format of `ts`, as long as it is ISO 8601 with the offset;
- the order of the fields;
- the quoting and the escaping of the values;
- whether an empty `msg` is written in plain text: a tool that reads the
  log takes a missing `msg` as empty;
- what an `extra` key equal to one of the keys above becomes, e.g. renamed
  with a prefix. An `extra` key never replaces `ts`, `lvl`, `comp`, `src`
  or `msg`, and never stops an entry from being written.

A tool that reads the log parses the fields by key, as `key=value` or as
JSON, rather than by position.

### Values

A value of `extra` may be of any type:

- strings, numbers and booleans are written as such: a JSON string, number
  or boolean in JSON;
- `nil` is written `null`;
- an error is written as its text, and so is any other value with a text
  form in its language, e.g. a duration;
- lists, maps and structures are written as their JSON encoding in JSON,
  if they have one, and as their text form otherwise.

C++ writes only the types of [Extra](#extra).

### Formats

`LoggerConfig.UseJSON` selects the format: `key=value` plain text, or one
JSON object per line. An entry never spans two lines: a newline in a value
is escaped.

```text
ts=2026-12-05T11:11:12.345+01:00 lvl=error comp=myapp.http src=client.go:412 msg="request failed" attempt=3 status=503
```

```text
{"ts":"2026-12-05T11:11:12.345+01:00","lvl":"error","comp":"myapp.http","src":"client.go:412","msg":"request failed","attempt":3,"status":503}
```

The examples show the fields. The languages differ within the latitude of
[Fields](#fields):

| | Go (logrus) | Python, C++ |
| - | ----------- | ----------- |
| order, plain text | `ts`, `lvl`, `msg`, then `comp`, `src` and the `extra` keys, sorted together | as in [Fields](#fields), then the `extra` keys, sorted |
| order, JSON | every key sorted | as in plain text |
| `extra` key equal to a key of [Fields](#fields) | prefixed with `fields.`, e.g. `fields.msg` | prefixed with `extra.`, e.g. `extra.msg` |
| empty `msg`, plain text | left out, as logrus's `TextFormatter` does | `msg=""` |
| quoted plain text value | one with a character other than a letter, a digit or one of `-._/@^+`, as a Go string literal | one that is empty, or has a space, a `"`, a `=` or a control character, as a JSON string |

## Logger

An entry is written if its level is at least as severe as the level of the
logger's tree; see [`LogLevel`](#enumerations). A disabled entry costs no
more than reading the level and comparing it, so that the `Debug` and
`Trace` calls can stay in the code.

Methods:

| Method | Description |
| ------ | ----------- |
| `Trace(msg string, [extra map of string to any])` | Writes an entry of level `LOG_LEVEL_TRACE`, with the message `msg` and the fields of `extra`. |
| `Debug(msg string, [extra map of string to any])` | Likewise, at `LOG_LEVEL_DEBUG`. |
| `Info(msg string, [extra map of string to any])` | Likewise, at `LOG_LEVEL_INFO`. |
| `Warning(msg string, [extra map of string to any])` | Likewise, at `LOG_LEVEL_WARNING`. |
| `Error(msg string, [extra map of string to any])` | Likewise, at `LOG_LEVEL_ERROR`. |
| `Fatal(msg string, [extra map of string to any])` | Likewise, at `LOG_LEVEL_FATAL`, then exits the process with status `1`. |
| `Panic(msg string, [extra map of string to any])` | Likewise, at `LOG_LEVEL_PANIC`, then panics, or raises an exception; see [Language Mapping](#results-and-errors). |
| `ChildLogger(comp string) -> logger *Logger` | A child logger; see [Child Loggers](#child-loggers). |
| `SetLevel(level LogLevel) -> err *LoggerError` | Sets the level of the logger's tree; see below. |
| `Close() -> err *LoggerError` | Closes the log file of the logger's tree; see below. |
| `StartCapture(maxSize int) -> err *LoggerError` | Sends the entries of the tree to a capture in memory; see [Testing Support](#testing-support). |
| `StopCapture() -> capture LoggerCapture` | Ends the capture, and returns what it holds; see [Testing Support](#testing-support). |

`SetLevel` sets the level of every logger of the tree, those already
created included, e.g. to turn `debug` on while the process runs. It is
the only setting that changes after the root is created: the format and the
destination stay those of its configuration. Errors:
`LOGGER_ERROR_CODE_INVALID_ARGUMENT`, for a value that is not a
[`LogLevel`](#enumerations); the level is then unchanged.

`Close` closes the log file of the tree, if any. The tree then writes to
stderr, with the same level and format, even if `Close` returns an error.
Without a log file, it does nothing, and returns `nil`. Errors:
`LOGGER_ERROR_CODE_CLOSE_FAILED`, if closing the file fails.

`SetLevel`, `Close`, `StartCapture` and `StopCapture` act on the whole
tree, whichever logger of the tree they are called through. They are for
the user's code that created the root, and its tests: a library calls none
of them on the logger it is given.

Every method may be called from any thread, and the entries of concurrent
calls never interleave. The package calls neither `Fatal` nor `Panic`
itself. It writes every enabled entry, with no rate limiting: code that
may log the same failure many times limits its own entries.

### Child Loggers

`ChildLogger(comp)` returns a child logger: it shares everything with this
logger, its destination, level and format, but its component:

| `comp` | Component of the child |
| ------ | ---------------------- |
| `"+<name>"`, i.e. starting with `+` | `<parent's component>.<name>`, or `<name>` if the parent's component is empty |
| anything else | `comp`, whatever the parent's component |

e.g. `root.ChildLogger("myapp")`, then `ChildLogger("+db")` of that child,
gives `myapp.db`.

The tree of a logger is the root it descends from, created by
[`NewRootLogger`](#newrootlogger),
[`NewDefaultRootLogger`](#newdefaultrootlogger) or
[`NewCaptureLogger`](#testing-support), and every logger created from that
root by `ChildLogger`. A `SetLevel` through
any of them applies to all of them. Two trees share
nothing, not even with other users of the same logging library in the
process, e.g. the user's own `logging` loggers in Python.

## NewRootLogger

`NewRootLogger(cfg LoggerConfig) -> (logger *Logger, err *LoggerError)`

Creates a root logger, configured with `cfg`: the root of a new tree of
loggers. Its component is empty, so its own entries have no `comp` field.
Errors: `LOGGER_ERROR_CODE_INVALID_CONFIG`, for an invalid value, e.g. a
negative `LogFileMaxSize`, or a log file that cannot be opened; `logger` is
then `nil`. With the defaults of [`NewLoggerConfig`](#loggerconfig), plain
text to stderr, it cannot fail.

The package creates no logger on its own, and holds none. The user's code
calls `NewRootLogger`, or [`NewDefaultRootLogger`](#newdefaultrootlogger),
once, at startup, before it creates the libraries that log, keeps the root,
and calls [`Close`](#logger) at exit. A library that logs
through the package takes a `*Logger` from its user, e.g. as an argument
of its constructor, rather than creating a root of its own, and gives each
of its components a `+<component>` child of it. When it is given `nil`, it
does not log.

Each call creates an independent [tree](#child-loggers).

## NewDefaultRootLogger

`NewDefaultRootLogger() -> logger *Logger`

A convenience for a program that needs no configuration: creates a root
logger with the defaults of [`NewLoggerConfig`](#loggerconfig), i.e. plain
text to stderr, at `LOG_LEVEL_INFO`. The result is that of
`NewRootLogger(NewLoggerConfig())`, and everything that
[`NewRootLogger`](#newrootlogger) says of its logger applies. It returns no
`err`, since `NewRootLogger` cannot fail with the defaults.

```text
root = NewDefaultRootLogger()
root.ChildLogger("myapp").Info("started")
```

## LoggerConfig

The configuration of the log, a structure:

| Field | Type | Key | Default |
| ----- | ---- | --- | ------- |
| `UseJSON` | `bool` | `use_json` | false |
| `LogLevel` | `LogLevel` | `log_level` | `LOG_LEVEL_INFO` |
| `DisableSrcFile` | `bool` | `disable_src_file` | false |
| `LogFile` | `string` | `log_file` | `stderr` |
| `LogFileMaxSize` | `int`, in bytes | `log_file_max_size` | 10485760 |
| `LogFileMaxBackupNum` | `int` | `log_file_max_backup_num` | 1 |

`NewLoggerConfig() -> config LoggerConfig` returns a configuration with all
the defaults. In Go, the zero value of `LoggerConfig` is not the defaults:
its `LogLevel` is `LOG_LEVEL_PANIC`, and its `LogFileMaxSize` of `0`
disables the rotation.

`UseJSON` selects JSON entries rather than plain text. `DisableSrcFile`
leaves out the `src` field.

The Key column is the field's name in a configuration file; see
[`NewLoggerConfigFromMap`](#newloggerconfigfrommap).

### Log File

`LogFile` is `stderr`, or the empty string, which stands for it too, or the
path of a file that the log appends to, and creates if it does not exist.
Its directory must exist.

The file is rotated when it reaches `LogFileMaxSize` bytes, keeping
`LogFileMaxBackupNum` older files. A `LogFileMaxSize` of `0` disables the
rotation. Each library has its own rule for the details:

| | Go (lumberjack) | Python (`RotatingFileHandler`) | C++ (spdlog `rotating_file_sink`) |
| - | --------------- | ------------------------------ | --------------------------------- |
| `LogFileMaxSize` | rounded up to whole megabytes | in bytes; the size of an entry is counted in characters | in bytes |
| rotation | before an entry would make the file larger than the size | before an entry would make the file reach the size | before an entry would make the file larger than the size |
| an entry larger than the size | lost | written alone in a new file | written alone in a new file |
| backup names | `<name>-<UTC time><ext>`, e.g. `app-2026-12-05T10-11-12.345.log` | `<LogFile>.1`, the newest, to `<LogFile>.<N>` | `<stem>.1<ext>`, the newest, to `<stem>.<N><ext>`, e.g. `app.1.log` |

`LogFileMaxBackupNum` is between `1` and `200000`: a smaller value is taken
as `1`, a larger one as `200000`, without an error; see [Design
Decisions](#design-decisions).

A log file is written by a single tree: two trees, in one process or in
two, writing the same file would rotate it at the wrong size, and could
lose entries. The package does not detect it.

If the log file cannot be written, e.g. a full disk, the entries are lost:
the log has nowhere to report it.

## NewLoggerConfigFromMap

`NewLoggerConfigFromMap(m map of string to any) -> (config LoggerConfig, err *LoggerError)`

Returns the configuration that `m` describes: a section of a configuration
file, e.g. `logger_config`, that the user's code has parsed, with the YAML
or JSON parser of its choice, into maps and scalars. The package itself
reads no configuration file. Every language accepts the same section.

```text
doc = the user's YAML parser(the configuration file)    # map of string to any
cfg, err = NewLoggerConfigFromMap(doc["logger_config"])
if err is not nil:
    print err to stderr, and exit with status 1
root, err = NewRootLogger(cfg)
```

The keys of `m` are those of [`LoggerConfig`](#loggerconfig), matched
exactly, case included. A key that is missing, or whose value is `nil`,
e.g. left empty in YAML, keeps its default, and a `nil` or empty `m`, e.g.
a missing section, gives the defaults.

Errors: `LOGGER_ERROR_CODE_INVALID_CONFIG`, for an unknown key or a value
that cannot be converted. Its `Text` lists every problem, joined by `"; "`,
in ascending order of the keys, e.g. `log_level: unknown level "verbose";
unknown key log_path`. A value out of range, e.g. a negative
`log_file_max_size`, is reported by `NewRootLogger`.

[docs/logger-config-reference.yaml](../docs/logger-config-reference.yaml)
documents the section, ready to copy into the user's configuration file.

### Conversions

| Key | Accepts |
| --- | ------- |
| `use_json`, `disable_src_file` | a `bool` |
| `log_level` | a `string`, one of the names of [`LogLevelName`](#enumerations), in any case, e.g. `info` or `INFO` |
| `log_file` | a `string` |
| `log_file_max_size` | an integer, in bytes, or a `string` in [Size Format](#size-format) |
| `log_file_max_backup_num` | an integer, taken into the range of [Log File](#log-file) |

An integer is a value of an integer type, or a floating-point number with
an integral value, e.g. `3.0`: some parsers, e.g. JSON ones, give every
number as a floating-point one. A `bool` is not an integer, even in a
language where it is a kind of integer, and an integer is not a `bool`. A
value of another type is a problem, e.g. `use_json: want a bool, got
"yes"`.

`m` is a `map[string]any` in Go, a `dict` or `None` in Python, and a
`std::map<std::string, std::any>` in C++, empty for a missing section, with
the scalar types of [Extra](#extra).

### Size Format

A size is a number, then an optional unit, with no space between them:

| Unit | Bytes |
| ---- | ----- |
| none, `B` | 1 |
| `KB` | 1024 |
| `MB` | 1048576 |
| `GB` | 1073741824 |

The units are binary, and compared without regard to case. The number is a
decimal floating-point number without a sign or an exponent, e.g. `10`,
`1.5` or `.5`. The size is the number times the unit, rounded down to a
whole number of bytes, e.g. `10MB` is `10485760`, `1.5KB` is `1536` and
`512` is `512`. Anything else is a problem, e.g. `log_file_max_size:
invalid size "10 MB"`. Each language then converts the size to the unit
of its library; see [Log File](#log-file).

## Testing Support

The tests of the user's code may check what it logs, through a capture: the
entries of a tree, held in memory in place of its destination. There are
two ways to capture, depending on who created the logger that the code
under test uses:

- the test creates the logger, and gives it to the code under test:
  `NewCaptureLogger` creates a root whose entries go to a capture from the
  start;
- the code under test uses a logger that it, or the application, created:
  `StartCapture` and `StopCapture` swap the destination of its tree for the
  duration of the test.

```text
# The test creates the logger:
log, err = NewCaptureLogger(NewLoggerConfig(), 0)        # 0: no size limit
component = NewComponent(log.ChildLogger("comp"))
component.Run()
capture = log.StopCapture()
check capture.Output, e.g. that a line has lvl=warning

# The application created it, as root:
err = root.StartCapture(65536)                           # keeps 64KB at most
... run the code under test ...
capture = root.StopCapture()                             # back to the log file
```

`NewCaptureLogger(cfg LoggerConfig, maxSize int) -> (logger *Logger, err *LoggerError)`
creates a root logger, configured with `cfg`, whose entries go to a capture
of `maxSize` bytes until `StopCapture`. It opens no log file: the fields of
`cfg` that describe the log file are ignored, and the tree writes to stderr
after `StopCapture`. Errors: as for [`NewRootLogger`](#newrootlogger), for
the fields of `cfg` that it uses, e.g. an invalid `LogLevel`, and
`LOGGER_ERROR_CODE_INVALID_ARGUMENT` for a negative `maxSize`.

`StartCapture(maxSize int)`, a method of [`Logger`](#logger), sends the
entries of the tree to a capture of `maxSize` bytes, `0` for no limit. Its
previous destination receives nothing until `StopCapture`; the level and
the format are kept. Errors:
`LOGGER_ERROR_CODE_CAPTURE_ACTIVE` if the tree already has a capture, which
goes on unchanged, and `LOGGER_ERROR_CODE_INVALID_ARGUMENT` for a negative
`maxSize`.

`StopCapture()` ends the capture, sends the entries to the destination of
the tree again, and returns a `LoggerCapture`. Without a capture, it does
nothing, and returns an empty `LoggerCapture`.

`LoggerCapture`, a structure:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `Output` | `bytes` | The entries captured, whole, one per line, in the order they were written. It belongs to the caller: the logger keeps no reference to it. |
| `Dropped` | `int` | The number of entries that did not fit in `maxSize`. Once one does not fit, every later one is dropped too, so `Output` is the start of the log. |

After a `Close` during a capture, `StopCapture` sends the entries to
stderr. A `SetLevel` applies at once. `Fatal` still exits the process
during a capture.

## Enumerations

`LogLevel` lists the levels, from the most to the least severe, numbered
from `0`, with their method and their name in `LogLevelName`.
`LoggerErrorCode` is in [Errors](#errors).

| `LogLevel` | Value | Method | `LogLevelName` |
| ---------- | ----- | ------ | -------------- |
| `LOG_LEVEL_PANIC` | `0` | `Panic` | `panic` |
| `LOG_LEVEL_FATAL` | `1` | `Fatal` | `fatal` |
| `LOG_LEVEL_ERROR` | `2` | `Error` | `error` |
| `LOG_LEVEL_WARNING` | `3` | `Warning` | `warning` |
| `LOG_LEVEL_INFO` | `4` | `Info` | `info` |
| `LOG_LEVEL_DEBUG` | `5` | `Debug` | `debug` |
| `LOG_LEVEL_TRACE` | `6` | `Trace` | `trace` |

`LogLevelName` is a read-only list of the names of the levels, indexed by
`LogLevel`. They are the names written in the `lvl` field, and the names a
configuration file uses for `log_level`.

## Errors

The package returns errors as `*LoggerError`, `nil` for success, or raises
them in Python; see [Results and Errors](#results-and-errors). A non-`nil`
`err` means that the call did not take effect, except for `Close`: the file
is released even when closing it fails, and `Close` is not retried.

Attributes:

| Name | Type | Description |
| ---- | ---- | ----------- |
| `Code` | `LoggerErrorCode` | The error code; read only. |
| `Text` | `string` | A description of the problem; read only. |

Methods:

| Method | Description |
| ------ | ----------- |
| `Error() -> text string` | Returns `"<Code>: <Text>"`, with `<Code>` the name of the code as written in this document, in every language, e.g. `LOGGER_ERROR_CODE_INVALID_CONFIG: cannot open the log file /var/log/myapp.log: permission denied`. In Python, this is `str(err)`. |

The user's code tells errors apart by `Code`, an enumeration of type
`LoggerErrorCode`:

| `LoggerErrorCode` | Returned when |
| ----------------- | ------------- |
| `LOGGER_ERROR_CODE_INVALID_CONFIG` | A value of a [`LoggerConfig`](#loggerconfig) is invalid, or the log file cannot be opened; in [`NewLoggerConfigFromMap`](#newloggerconfigfrommap), a key is unknown, or a value cannot be converted. |
| `LOGGER_ERROR_CODE_CLOSE_FAILED` | Closing the log file, in [`Close`](#logger), fails, e.g. because the data could not be written to the disk. |
| `LOGGER_ERROR_CODE_CAPTURE_ACTIVE` | [`StartCapture`](#testing-support) is called while a capture of the tree is active. |
| `LOGGER_ERROR_CODE_INVALID_ARGUMENT` | An argument is invalid: a negative `maxSize` in [`StartCapture`](#testing-support) or `NewCaptureLogger`, or a value that is not a `LogLevel` in [`SetLevel`](#logger). |

## Language Mapping

Each language follows its idioms, but every name of this document remains
recognizable.

### Names

| Generic | Go | Python | C++ |
| ------- | -- | ------ | --- |
| package `loggerx` | the module `github.com/bgp59/loggerx/src/go/loggerx`, package `loggerx` | the import package `loggerx` | the namespace `loggerx`, header `loggerx/loggerx.h` |
| `Logger` | an interface | an abstract base class | an abstract class |
| method, e.g. `ChildLogger` | `ChildLogger` | `child_logger` | `ChildLogger` |
| level method, e.g. `Warning` | `Warning` | `warning` | `Warning` |
| structure `LoggerConfig` | a `struct` | a `dataclass`, whose field defaults are the defaults | a `struct`, whose default member initializers are the defaults |
| field, e.g. `UseJSON` | `UseJSON` | `UseJSON` | `use_json` |
| `NewLoggerConfig` | `NewLoggerConfig` | `new_logger_config`, which returns `LoggerConfig()` | `NewLoggerConfig`, which returns `LoggerConfig{}` |
| function, e.g. `NewRootLogger` | `NewRootLogger` | `new_root_logger` | `NewRootLogger` |
| enumeration `LogLevel` | `LogLevel`, an `int32` type | `LogLevel`, an `enum.IntEnum` | `LogLevel`, an unscoped `enum` with the underlying type `int32_t` |
| enumeration value, e.g. `LOG_LEVEL_INFO` | `LogLevelInfo` | `LOG_LEVEL_INFO`, a module constant bound to the member | `kLogLevelInfo` |
| error code, e.g. `LOGGER_ERROR_CODE_INVALID_CONFIG` | `LoggerErrorCodeInvalidConfig` | `LOGGER_ERROR_CODE_INVALID_CONFIG` | `kLoggerErrorCodeInvalidConfig` |
| `LogLevelName` | `LogLevelName`, a `[...]string` array | `log_level_name`, a `tuple` | `kLogLevelName`, a `constexpr std::array<std::string_view, 7>` |
| `LoggerCapture` | a `struct` with `Output []byte` and `Dropped int` | a `dataclass` with `Output: bytes` and `Dropped: int` | a `struct` with `std::string output` and `int64_t dropped` |
| `LoggerError` | a `struct` with `Code` and `Text` | an exception with `Code` and `Text` | a class with the accessors `code()` and `text()` |
| `int` | `int` | `int` | `int64_t` |
| `bytes` | `[]byte` | `bytes` | `std::string` |

### Results and Errors

- Go:
  - returns `err` as in the signatures, a `*LoggerError`, never the `error`
    interface, so that a `nil` result is a true `nil`. The caller tests
    `err.Code`. `*LoggerError` implements `error`;
  - returns both the result and `err` of a function that has both, e.g.
    `(Logger, *LoggerError)` for `NewRootLogger`;
  - makes one exception, `Logger.Close`, which returns `error`, so that
    `Logger` is an `io.Closer`: a true `nil` on success, and otherwise the
    `*LoggerError`, which the caller gets back with `errors.As`.
- Python returns the results other than `err`: nothing, or the single
  result. In place of a non-`nil` `err` it raises `LoggerError`, with the
  same `Code` and `Text`.
- C++ returns `err` as a `std::shared_ptr<LoggerError>`. A function with a
  result and `err` returns `err`, and writes the result to an output
  parameter, a reference after the inputs, e.g.
  `std::shared_ptr<LoggerError> NewRootLogger(const LoggerConfig& cfg,
  std::shared_ptr<Logger>& logger)`; on error, `logger` is set to `nullptr`.
  A function with a result and no `err` returns the result, e.g.
  `std::shared_ptr<Logger> NewDefaultRootLogger()`.
  It throws no exception, except in `Panic`.

| | Go | Python | C++ |
| - | -- | ------ | --- |
| `Fatal`'s exit | `os.Exit(1)` | `os._exit(1)`, after flushing the log | `std::_Exit(1)`, after flushing the log |
| `Panic` | `panic`, with the `*logrus.Entry` | `raise RuntimeError(msg)` | `throw std::runtime_error(msg)` |

`Panic` throws in C++, although the Google C++ Style Guide forbids
exceptions: unwinding is the only way to give control back to a caller up
the stack, e.g. a thread pool that drops a task that panics.

### Extra

| | Go | Python | C++ |
| - | -- | ------ | --- |
| `extra` | a variadic `extra ...map[string]any`, of which only `extra[0]` is used | a keyword parameter `extra: dict[str, Any] \| None = None` | two overloads of each level method, without and with `const std::map<std::string, std::any>& extra` |
| text form of a value | `fmt.Sprint(v)` | `str(v)` | see below |

In C++, a value of `extra` is a `std::any`, written by its type:

| Type of the value | Written as |
| ----------------- | ---------- |
| `std::string`, `std::string_view`, `const char*` | a string |
| `bool` | a `bool` |
| `int`, `int64_t`, `uint64_t` | an integer |
| `double` | a floating-point number |
| `std::nullptr_t` | `null` |
| `std::shared_ptr<LoggerError>` | an error, or `null` if it is `nullptr` |
| `std::chrono::nanoseconds` | the text that Go's `time.Duration.String()` gives for the same duration, e.g. `1.5s` |
| `std::vector<std::any>`, `std::map<std::string, std::any>` | a list or a map, whose elements are written by the same rules |
| any other | the text `<unsupported>` |

## Design Decisions

1. **Backing libraries**: each language builds on the logging library of
   the [Overview](#overview) rather than writing the entries and rotating
   the file itself, and accepts the library's own entry format and
   rotation, within the latitude of [Fields](#fields) and [Log
   File](#log-file). Each was chosen because:

   | Language | Reasons |
   | -------- | ------- |
   | Go | all seven levels as methods, numbered as `LogLevel`; text and JSON formatters; fields, and child loggers that share the configuration, through `WithFields`. `log/slog` has no `trace`, `fatal` or `panic` level, and zap no `trace` level and no `key=value` text. |
   | Python | no dependency; size rotation with numbered backups; the formatters for the two formats are a few lines. structlog and loguru add a dependency, and loguru a global logger and timestamped backups. |
   | C++ | levels, sinks for stderr, files and tests, and size rotation; widely used. It has no structured fields, so `loggerx` writes the fields itself. Quill's API is macros only, and Boost.Log is heavy and has no JSON. |

   In Go, the user's module gets logrus and lumberjack as dependencies.
   Python adds none. C++ compiles spdlog into its static library; see
   [Releases](project-layout.md#releases).

1. **`LogFileMaxBackupNum` from `1` to `200000`**: `200000` is the most
   that spdlog's `rotating_file_sink` accepts, and Python's
   `RotatingFileHandler`, like spdlog, renames up to that many files at
   each rotation. One bound for every language gives one configuration
   file the same number of backups everywhere. Below `1`, the libraries
   disagree: lumberjack reads `0` as no limit, `RotatingFileHandler` as no
   rotation, and spdlog as no backup.

1. **C++ `extra` values are `std::any`**: the user's code passes any value,
   as in the other languages. An exportable variant type, e.g. `LogValue`,
   would let the compiler catch a value of an unknown type, but would add a
   type to the user API.
