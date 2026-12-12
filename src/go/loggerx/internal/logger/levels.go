package logger

import "github.com/sirupsen/logrus"

// LogLevel is a level of the log, from the most to the least severe; see
// Enumerations in specs/user-api.md. Its values are those of logrus.Level,
// so that a LogLevel converts to a logrus.Level as is.
type LogLevel int32

// The levels; see Enumerations in specs/user-api.md.
const (
	LogLevelPanic   LogLevel = LogLevel(logrus.PanicLevel)
	LogLevelFatal   LogLevel = LogLevel(logrus.FatalLevel)
	LogLevelError   LogLevel = LogLevel(logrus.ErrorLevel)
	LogLevelWarning LogLevel = LogLevel(logrus.WarnLevel)
	LogLevelInfo    LogLevel = LogLevel(logrus.InfoLevel)
	LogLevelDebug   LogLevel = LogLevel(logrus.DebugLevel)
	LogLevelTrace   LogLevel = LogLevel(logrus.TraceLevel)
)

// LogLevelName holds the names of the levels, indexed by LogLevel: the
// names of the lvl field, which logrus.Level.String gives too, and of the
// log_level configuration key; see Enumerations in specs/user-api.md.
var LogLevelName = [...]string{
	LogLevelPanic:   "panic",
	LogLevelFatal:   "fatal",
	LogLevelError:   "error",
	LogLevelWarning: "warning",
	LogLevelInfo:    "info",
	LogLevelDebug:   "debug",
	LogLevelTrace:   "trace",
}

// valid tells whether l is one of the levels.
func (l LogLevel) valid() bool {
	return l >= LogLevelPanic && l <= LogLevelTrace
}
