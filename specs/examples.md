# loggerx Examples

<!-- TOC tocDepth:2..3 chapterDepth:2..6 -->

- [Overview](#overview)
- [Layout](#layout)
- [Rules](#rules)
- [Examples](#examples)
  - [quick-start](#quick-start)
  - [levels](#levels)
  - [child-loggers](#child-loggers)
  - [config-map](#config-map)
  - [set-level](#set-level)
  - [log-file](#log-file)
  - [capture](#capture)

<!-- /TOC -->

## Overview

The examples show the [User API](user-api.md) at work, one use case each.
Every language implements every example, as a standalone program. This
document says what each one does, in the pseudo-code of the User API's
[Conventions](user-api.md#conventions), and what its output shows.

## Layout

Each example is a directory named after it, under
`src/LANG/loggerx/examples/`, e.g. `src/go/loggerx/examples/quick-start/`:

| Language | Program | Test, for [capture](#capture) |
| -------- | ------- | ----------------------------- |
| Go | `main.go`, a `package main` that imports the module's root package | `capture_test.go`, run by `go test` |
| Python | `main.py`, run as `python main.py` against the installed package | `test_capture.py`, run by `unittest` |
| C++ | `main.cpp`, an executable target `loggerx_example_<name>`, with `-` -> `_`, e.g. `loggerx_example_quick_start`, linked to `loggerx::loggerx` | `main.cpp`, an executable registered with CTest, which exits with a non-zero status on failure |

## Rules

- An example uses only the exportable names, and the language's standard
  library: the user's view of the package.
- An example runs as is, and needs no argument, file or privilege. The
  log entries go to stderr, or to a temporary directory that it removes;
  its own output, the `print` lines, goes to stdout.
- An example checks every `err`, as [quick-start](#quick-start) does; the
  other examples leave the check out of their pseudo-code.
- An example exits with status `0`. The package's tests build and run
  every example, so that none drifts from the API.
- An example follows its language's idioms, and keeps the steps of its
  pseudo-code, in their order, so that the examples read alike across
  languages.
- The examples are not part of a [release](project-layout.md#releases).

## Examples

### quick-start

The [Quick Start](user-api.md#quick-start), writing to stderr:

```text
root, err = NewRootLogger(NewLoggerConfig())       # plain text to stderr
if err is not nil:
    print err to stderr, and exit with status 1
log = root.ChildLogger("myapp")
log.Info("started", {"version": "1.2.0"})
db = log.ChildLogger("+db")
db.Warning("slow query", {"table": "items", "duration": 1.5 seconds})
root.Close()
```

Shows: the [fields](user-api.md#fields) of an entry, `comp=myapp` and
`comp=myapp.db`, and that the default level, `info`, writes both entries.

### levels

Every level method, and what `Panic` does:

```text
cfg = NewLoggerConfig(); cfg.LogLevel = LOG_LEVEL_TRACE
root, err = NewRootLogger(cfg)
log = root.ChildLogger("levels")
log.Trace("trace"); log.Debug("debug"); log.Info("info")
log.Warning("warning")
log.Error("error", {"err": an error with the text "boom"})
recover from, or catch:
    log.Panic("panic")
print "recovered: <the value recovered>" to stdout
# not Fatal: it would exit with status 1
```

Shows: one entry per level, an error value in `extra`, and how each
language [recovers from `Panic`](user-api.md#results-and-errors).

### child-loggers

A library that takes its logger from its user, as
[NewRootLogger](user-api.md#newrootlogger) describes:

```text
Client:                                            # the library
    NewClient(logger) -> client:
        client.log = logger is nil ? nil : logger.ChildLogger("+client")
    Get(url):
        if client.log is not nil:
            client.log.Info("get", {"url": url})

root, err = NewRootLogger(NewLoggerConfig())
NewClient(root.ChildLogger("somelib")).Get("http://a")   # comp=somelib.client
NewClient(root.ChildLogger("other")).Get("http://b")     # comp=other.client
NewClient(nil).Get("http://c")                           # no entry
```

Shows: [child loggers](user-api.md#child-loggers) with `+<name>`, the same
library under two components, and a library given no logger.

### config-map

A root logger from a configuration section, with
[`NewLoggerConfigFromMap`](user-api.md#newloggerconfigfrommap):

```text
# C++: builds the map in the code, without a JSON parser
doc = parse '{"logger_config": {"log_level": "debug", "use_json": true,
                                "log_file_max_size": "10MB"}}'
cfg, err = NewLoggerConfigFromMap(doc["logger_config"])
root, err = NewRootLogger(cfg)
root.ChildLogger("myapp").Debug("configured", {"max_size": cfg.LogFileMaxSize})

cfg, err = NewLoggerConfigFromMap({"log_level": "verbose", "log_path": "x"})
print err.Error() to stdout    # unknown level "verbose"; unknown key log_path
```

Shows: a JSON entry at level `debug`, the [size format](user-api.md#size-format)
read as `10485760`, and an error that lists every problem.

### set-level

[`SetLevel`](user-api.md#logger) on a running tree:

```text
root, err = NewRootLogger(NewLoggerConfig())
log = root.ChildLogger("myapp")
log.Debug("hidden")                                # below info: not written
err = root.SetLevel(LOG_LEVEL_DEBUG)               # through the root
log.Debug("shown")                                 # a child created before
err = log.SetLevel(7)              # through a child; 7, cast as the language
                                   # needs, is not a LogLevel
print err.Error() to stdout
log.Debug("still shown")                           # the level is unchanged
```

Shows: a level applied to a logger created before it, through any logger
of the tree, and an invalid level rejected without effect.

### log-file

A rotated [log file](user-api.md#log-file):

```text
dir = a new temporary directory
cfg = NewLoggerConfig()
cfg.LogFile = dir + "/app.log"
cfg.LogFileMaxSize = 1048576                       # 1MB, Go's smallest size
cfg.LogFileMaxBackupNum = 2
root, err = NewRootLogger(cfg)
log = root.ChildLogger("myapp")
for i = 1 to 3000:
    log.Info("filler", {"i": i, "pad": a string of 1000 "x"})
root.Close()
in Go, wait up to 1 second until dir holds at most 2 backups, then go on
print the name and the size of each file of dir, sorted by name, to stdout
remove dir
```

Shows: two backups of about 1MB each, and the current file, named as the
language's library names them; see the [Log File](user-api.md#log-file)
table. Go waits because lumberjack deletes the extra backups in a
goroutine that `Close` does not wait for.

### capture

A test of code that logs, with [Testing Support](user-api.md#testing-support):

```text
Greeter:                                           # the code under test
    NewGreeter(logger) -> greeter: greeter.log = logger
    Greet(name):
        if name is empty:
            greeter.log.Warning("empty name")
        else:
            greeter.log.Info("hello", {"name": name})

test the logger created by the test:
    log, err = NewCaptureLogger(NewLoggerConfig(), 0)
    NewGreeter(log.ChildLogger("greeter")).Greet("")
    capture = log.StopCapture()
    # check fields, e.g. lvl=warning, not whole lines: entries differ
    # across languages
    check that capture.Output has one line, with lvl=warning and
          comp=greeter, and that capture.Dropped is 0

test the logger of the application, with a size limit:
    root, err = NewRootLogger(NewLoggerConfig())
    err = root.StartCapture(200)
    greeter = NewGreeter(root.ChildLogger("greeter"))
    for i = 1 to 10:
        greeter.Greet("name")
    capture = root.StopCapture()
    check that capture.Output is empty or ends with a newline, that
          capture.Dropped is above 0, and that the lines and the dropped
          entries add up to 10
```

Shows: the two ways to capture, the checks a test makes on `Output`, and
`Dropped` once `maxSize` is reached.
