// Package loggerx is a structured logger: key=value or JSON entries, child
// loggers named after their component, and a size-rotated log file. It is
// built on [logrus], with [lumberjack] for the rotation, and has the same
// API, configuration and entries as its Python and C++ versions; see the
// [User API].
//
// # Quick Start
//
// The program creates one root logger at startup, logs through child
// loggers of it, and closes it at exit:
//
//	cfg := loggerx.NewLoggerConfig()
//	cfg.LogFile = "/var/log/myapp.log"
//	cfg.LogLevel = loggerx.LogLevelDebug
//	root, err := loggerx.NewRootLogger(cfg)
//	if err != nil {
//		fmt.Fprintln(os.Stderr, err) // no log to write to
//		os.Exit(1)
//	}
//	defer root.Close()
//
//	log := root.ChildLogger("myapp")
//	log.Info("started", map[string]any{"version": "1.2.0"})
//
//	db := log.ChildLogger("+db") // comp=myapp.db
//	db.Debug("connected", map[string]any{"host": "db-1", "port": 5432})
//
// A program that needs no configuration creates its root with
// [NewDefaultRootLogger], which returns no error:
//
//	root := loggerx.NewDefaultRootLogger() // plain text to stderr
//	defer root.Close()
//
// # Log Entries
//
// Each entry is one line, key=value plain text by default, or a JSON object
// if [LoggerConfig].UseJSON is set:
//
//	ts="2026-12-05T11:11:12.345+01:00" lvl=error msg="request failed" attempt=3 comp=myapp.http src="client.go:412" status=503
//	{"attempt":3,"comp":"myapp.http","lvl":"error","msg":"request failed","src":"client.go:412","status":503,"ts":"2026-12-05T11:11:12.345+01:00"}
//
// The fields are:
//
//   - ts, the local time, with the milliseconds and the offset from UTC;
//   - lvl, the name of the level, from [LogLevelName];
//   - msg, the message; plain text leaves out an empty one;
//   - comp, the component of the logger, unless it is empty;
//   - src, the file:line of the call, unless [LoggerConfig].DisableSrcFile
//     is set;
//   - the keys of extra, the optional map argument of the level methods,
//     of which only the first is used.
//
// Plain text writes ts, lvl and msg first, then the other keys sorted; JSON
// sorts every key. An extra key equal to one of the keys above is prefixed
// with "fields.", e.g. fields.msg, or again, e.g. fields.fields.msg, if
// extra holds that key already, so that no value replaces another. Use only
// letters, digits, '_', '.' and '-' in the extra keys: they are written
// unchecked.
//
// A value of extra is written as its JSON encoding in JSON, and as
// fmt.Sprint gives it in plain text. In both formats, nil is written null,
// and an error, or any other value with a String method, e.g. a
// [time.Duration], is written as its text. Plain text quotes a value, as a
// Go string literal, if it has a character other than a letter, a digit or
// one of -._/@^+, so that an entry never spans two lines.
//
// # Levels
//
// [LogLevel] runs from [LogLevelPanic], the most severe, to
// [LogLevelTrace]. An entry is written if its level is at least as severe
// as the level of the logger's tree. A disabled entry costs a read of the
// level and one comparison, so that Debug and Trace calls can stay in the
// code. Fatal exits the process with status 1, and Panic panics with the
// *logrus.Entry of the entry, after writing it.
//
// # Child Loggers And Trees
//
// [Logger].ChildLogger returns a logger that shares everything with its
// parent but its component: "+name" appends name to the parent's
// component, and any other value replaces it. A root and the loggers
// created from it form a tree, which shares the level, the format and the
// destination. SetLevel, Close, StartCapture and StopCapture act on the
// whole tree, through any of its loggers. Two trees share nothing.
//
// A library that logs takes a [Logger] from its user, e.g. as an argument
// of its constructor, rather than creating a root of its own, and gives
// each of its components a "+component" child of it. When it is given nil,
// it does not log.
//
// # Configuration
//
// [NewLoggerConfig] returns the defaults: plain text to stderr, at
// [LogLevelInfo]. The zero [LoggerConfig] is not the defaults.
// [NewDefaultRootLogger] creates a root with them.
//
// [NewLoggerConfigFromMap] reads a section of the application's
// configuration file, which the application parses with the YAML or JSON
// parser of its choice; the package reads no file. The keys are use_json,
// log_level, disable_src_file, log_file, log_file_max_size and
// log_file_max_backup_num, and a missing or nil key keeps its default.
// docs/logger-config-reference.yaml documents the section:
//
//	logger_config:
//	  log_level: debug
//	  log_file: /var/log/myapp.log
//	  log_file_max_size: 10MB
//
// A size is a number, then an optional unit, B, KB, MB or GB, binary and in
// any case, e.g. "10MB" or "1.5KB", or an integer number of bytes.
//
// # Log File
//
// [LoggerConfig].LogFile is "stderr", or "", or the path of a file that the
// log appends to, and creates if missing; its directory must exist. The
// file is rotated before an entry would make it larger than
// LogFileMaxSize, rounded up to whole megabytes, keeping
// LogFileMaxBackupNum older files, named after the UTC time of the
// rotation, e.g. app-2026-12-05T10-11-12.345.log. A LogFileMaxSize of 0
// disables the rotation. An entry larger than the size is lost. lumberjack
// deletes the extra backups in a goroutine that Close does not wait for.
//
// A log file is written by a single tree: the package does not detect two
// trees writing the same file.
//
// # Testing
//
// The tests of code that logs check what it logs through a capture, held
// in memory in place of the destination of a tree:
//
//   - [NewCaptureLogger] creates a root whose entries go to a capture from
//     the start, for a test that gives the logger to the code under test;
//   - [Logger].StartCapture swaps the destination of an existing tree, for
//     a test of code that uses the logger of the application.
//
// [Logger].StopCapture ends the capture, and returns a [LoggerCapture].
// Check its fields, e.g. lvl=warning, rather than whole lines.
//
// # Errors
//
// The functions and methods return a *[LoggerError], nil on success, never
// the error interface, so that a nil result is a true nil. Tell the errors
// apart by their Code, a [LoggerErrorCode]. Close is the exception: it
// returns an error, so that a [Logger] is an [io.Closer], and the
// *LoggerError is obtained with [errors.As].
//
// # Concurrency
//
// Every method may be called from any goroutine, and the entries of
// concurrent calls never interleave. The package writes every enabled
// entry, with no rate limiting, and calls neither Fatal nor Panic itself.
//
// [logrus]: https://github.com/sirupsen/logrus
// [lumberjack]: https://github.com/natefinch/lumberjack
// [User API]: https://github.com/bgp59/loggerx/blob/main/specs/user-api.md
package loggerx

// docs/GoAPI.md is the Markdown version of the doc comments, generated by
// gomarkdoc; TestGoAPIMarkdown runs this command with --check.
//go:generate go run github.com/princjef/gomarkdoc/cmd/gomarkdoc@v1.1.0 --output ../../../docs/GoAPI.md --repository.url https://github.com/bgp59/loggerx --repository.default-branch main --repository.path /src/go/loggerx/ .
