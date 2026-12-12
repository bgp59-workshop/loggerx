package loggerx

import "github.com/bgp59/loggerx/src/go/loggerx/internal/logger"

// Logger writes the entries of a component, and acts on the tree of
// loggers it belongs to. Its methods are:
//
//	Trace(msg string, extra ...map[string]any)
//	Debug(msg string, extra ...map[string]any)
//	Info(msg string, extra ...map[string]any)
//	Warning(msg string, extra ...map[string]any)
//	Error(msg string, extra ...map[string]any)
//	Fatal(msg string, extra ...map[string]any)
//	Panic(msg string, extra ...map[string]any)
//	ChildLogger(comp string) Logger
//	SetLevel(level LogLevel) *LoggerError
//	Close() error
//	StartCapture(maxSize int) *LoggerError
//	StopCapture() LoggerCapture
//
// The level methods write an entry of their level, with the message msg
// and the fields of extra[0], if any. Fatal then exits the process with
// status 1, even if its level is disabled, and Panic panics with the
// *logrus.Entry of the entry.
//
// ChildLogger returns a logger of the same tree whose component is comp,
// or, if comp is "+name", name appended to this logger's component, with a
// '.' if this one is not empty.
//
// SetLevel sets the level of every logger of the tree, those already
// created included. It returns an error of code
// [LoggerErrorCodeInvalidArgument], and changes nothing, for a level that
// is not a [LogLevel]. The level is the only setting that changes after
// [NewRootLogger].
//
// Close closes the log file of the tree, if any; the tree then writes to
// stderr, even if Close fails. Without a log file it does nothing. It
// returns nil on success, and otherwise a *LoggerError of code
// [LoggerErrorCodeCloseFailed].
//
// StartCapture sends the entries of the tree to a capture of maxSize bytes,
// 0 for no limit, until StopCapture; the previous destination receives
// nothing meanwhile. It returns an error of code
// [LoggerErrorCodeCaptureActive] if the tree already has a capture, which
// goes on unchanged, and of code [LoggerErrorCodeInvalidArgument] for a
// negative maxSize.
//
// StopCapture ends the capture, sends the entries to the destination of
// the tree again, stderr if Close was called meanwhile, and returns what
// the capture holds. Without a capture, it returns an empty
// [LoggerCapture].
//
// SetLevel, Close, StartCapture and StopCapture act on the whole tree. They
// are for the code that created the root, and its tests: a library calls
// none of them on the logger it is given.
type Logger = logger.Logger

// LoggerConfig is the configuration of a tree:
//
//	type LoggerConfig struct {
//		UseJSON             bool     // JSON rather than plain text; default false
//		LogLevel            LogLevel // the least severe level written; default LogLevelInfo
//		DisableSrcFile      bool     // leave out the src field; default false
//		LogFile             string   // "stderr", "" for stderr too, or a path; default "stderr"
//		LogFileMaxSize      int      // bytes, rounded up to MB; 0: no rotation; default 10MB
//		LogFileMaxBackupNum int      // older files kept, taken into [1, 200000]; default 1
//	}
//
// Its zero value is not the defaults: its LogLevel is [LogLevelPanic], and
// its LogFileMaxSize disables the rotation. Start from [NewLoggerConfig] or
// [NewLoggerConfigFromMap].
type LoggerConfig = logger.LoggerConfig

// LoggerCapture is what a capture holds when it ends:
//
//	type LoggerCapture struct {
//		Output  []byte // the entries captured, whole, one per line
//		Dropped int    // the entries that did not fit in maxSize
//	}
//
// Output belongs to the caller. Once an entry does not fit in maxSize,
// every later one is dropped too, so that Output is the start of the log.
type LoggerCapture = logger.LoggerCapture

// LoggerError is an error of the package:
//
//	type LoggerError struct {
//		Code LoggerErrorCode // tells the errors apart
//		Text string          // describes the problem
//	}
//
// Its Error method returns "<code name>: <Text>", e.g.
// "LOGGER_ERROR_CODE_INVALID_CONFIG: cannot open the log file
// /var/log/myapp.log: permission denied". A non-nil *LoggerError means that
// the call did not take effect, except for Close, which releases the file
// even when it fails.
type LoggerError = logger.LoggerError

// LoggerErrorCode tells the errors of the package apart.
type LoggerErrorCode = logger.LoggerErrorCode

// LogLevel is a level of the log. Its values are those of logrus.Level.
type LogLevel = logger.LogLevel

// The levels, from the most to the least severe, numbered from 0.
const (
	LogLevelPanic   = logger.LogLevelPanic
	LogLevelFatal   = logger.LogLevelFatal
	LogLevelError   = logger.LogLevelError
	LogLevelWarning = logger.LogLevelWarning
	LogLevelInfo    = logger.LogLevelInfo
	LogLevelDebug   = logger.LogLevelDebug
	LogLevelTrace   = logger.LogLevelTrace
)

// The error codes.
const (
	// LoggerErrorCodeInvalidConfig: a value of a LoggerConfig is invalid, or
	// the log file cannot be opened; in NewLoggerConfigFromMap, a key is
	// unknown, or a value cannot be converted.
	LoggerErrorCodeInvalidConfig = logger.LoggerErrorCodeInvalidConfig
	// LoggerErrorCodeCloseFailed: closing the log file failed.
	LoggerErrorCodeCloseFailed = logger.LoggerErrorCodeCloseFailed
	// LoggerErrorCodeCaptureActive: StartCapture was called while the tree
	// has a capture.
	LoggerErrorCodeCaptureActive = logger.LoggerErrorCodeCaptureActive
	// LoggerErrorCodeInvalidArgument: a negative maxSize, or a level that is
	// not a LogLevel in SetLevel.
	LoggerErrorCodeInvalidArgument = logger.LoggerErrorCodeInvalidArgument
)

// LogLevelName holds the names of the levels, indexed by [LogLevel]: "panic",
// "fatal", "error", "warning", "info", "debug" and "trace". They are the
// names of the lvl field, and of the log_level configuration key. It is a
// copy: changing it changes nothing in the package.
var LogLevelName = logger.LogLevelName

// NewLoggerConfig returns a configuration with all the defaults: plain text
// to stderr, at [LogLevelInfo], with the src field.
func NewLoggerConfig() LoggerConfig {
	return logger.NewLoggerConfig()
}

// NewLoggerConfigFromMap returns the configuration that m describes: a
// section of a configuration file that the caller has parsed into maps and
// scalars, e.g. with encoding/json or a YAML parser. The keys of m are
// those of docs/logger-config-reference.yaml, matched with their case. A
// missing key, or one whose value is nil, keeps its default, and a nil or
// empty m gives the defaults.
//
// The values are converted as follows:
//
//   - use_json, disable_src_file: a bool;
//   - log_level: a string, the name of a level in any case, e.g. "INFO";
//   - log_file: a string;
//   - log_file_max_size: an integer number of bytes, or a size string, e.g.
//     "10MB" or "1.5KB";
//   - log_file_max_backup_num: an integer, taken into [1, 200000].
//
// An integer is a value of an integer type, or a floating-point number with
// an integral value, as JSON parsers give every number; a bool is not an
// integer.
//
// It returns an error of code [LoggerErrorCodeInvalidConfig] for an unknown
// key or a value that cannot be converted, whose Text lists every problem,
// in ascending order of the keys, joined by "; ". A value out of range, e.g.
// a negative size, is reported by [NewRootLogger].
func NewLoggerConfigFromMap(m map[string]any) (LoggerConfig, *LoggerError) {
	return logger.NewLoggerConfigFromMap(m)
}

// NewRootLogger returns the root logger of a new tree, configured with cfg.
// Its component is empty, so that its own entries have no comp field.
//
// It returns an error of code [LoggerErrorCodeInvalidConfig], and a nil
// Logger, for an invalid value, e.g. a negative LogFileMaxSize, or a log
// file that cannot be opened. With the defaults of [NewLoggerConfig], it
// cannot fail.
//
// The program calls it once, at startup, keeps the root, and calls Close at
// exit.
func NewRootLogger(cfg LoggerConfig) (Logger, *LoggerError) {
	return logger.NewRootLogger(cfg)
}

// NewDefaultRootLogger returns the root logger of a new tree, configured
// with the defaults of [NewLoggerConfig]: plain text to stderr, at
// [LogLevelInfo]. It is [NewRootLogger] for a program that needs no
// configuration, without the error, since the defaults cannot fail.
func NewDefaultRootLogger() Logger {
	return logger.NewDefaultRootLogger()
}

// NewCaptureLogger returns the root logger of a new tree, configured with
// cfg, whose entries go to a capture of maxSize bytes, 0 for no limit,
// until StopCapture; the tree then writes to stderr. It opens no log file:
// the fields of cfg that describe it are ignored.
//
// It returns the errors of [NewRootLogger] for the fields of cfg that it
// uses, e.g. an invalid LogLevel, and an error of code
// [LoggerErrorCodeInvalidArgument] for a negative maxSize.
func NewCaptureLogger(cfg LoggerConfig, maxSize int) (Logger, *LoggerError) {
	return logger.NewCaptureLogger(cfg, maxSize)
}
