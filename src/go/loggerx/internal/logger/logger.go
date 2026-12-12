// Package logger implements the User API of loggerx, specs/user-api.md, on
// top of logrus, with lumberjack for the rotation of the log file. It
// defines the exportable names too, which the module's root package
// re-exports; every other name is internal.
//
// A tree of loggers maps onto one logrus.Logger, which holds the level,
// the formatter and the destination that the loggers of the tree share. A
// Logger is a component name over that logrus.Logger: each entry is a
// logrus.Entry whose Data holds comp, src and the extra fields.
package logger

import (
	"errors"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"sync"
	"time"

	"github.com/sirupsen/logrus"
)

// Logger writes the entries of a component, and acts on the tree of
// loggers it belongs to; see Logger in specs/user-api.md. Of each extra
// argument of a level method, only extra[0] is used; see Extra in
// specs/user-api.md.
type Logger interface {
	// Trace writes an entry of level LogLevelTrace.
	Trace(msg string, extra ...map[string]any)
	// Debug writes an entry of level LogLevelDebug.
	Debug(msg string, extra ...map[string]any)
	// Info writes an entry of level LogLevelInfo.
	Info(msg string, extra ...map[string]any)
	// Warning writes an entry of level LogLevelWarning.
	Warning(msg string, extra ...map[string]any)
	// Error writes an entry of level LogLevelError.
	Error(msg string, extra ...map[string]any)
	// Fatal writes an entry of level LogLevelFatal, then exits the process
	// with status 1, through logrus's Logger.Exit.
	Fatal(msg string, extra ...map[string]any)
	// Panic writes an entry of level LogLevelPanic, then panics with the
	// *logrus.Entry, as logrus does.
	Panic(msg string, extra ...map[string]any)
	// ChildLogger returns a child logger, whose component is comp, or, if
	// comp is "+<name>", <name> under this logger's component; see Child
	// Loggers in specs/user-api.md.
	ChildLogger(comp string) Logger
	// SetLevel sets the level of the tree.
	SetLevel(level LogLevel) *LoggerError
	// Close closes the log file of the tree, if any; the tree then writes
	// to stderr. It returns a true nil on success, and otherwise a
	// *LoggerError, so that Logger is an io.Closer; see Results and Errors
	// in specs/user-api.md.
	Close() error
	// StartCapture sends the entries of the tree to a capture of maxSize
	// bytes, 0 for no limit; see Testing Support in specs/user-api.md.
	StartCapture(maxSize int) *LoggerError
	// StopCapture ends the capture of the tree, and returns what it holds;
	// see Testing Support in specs/user-api.md.
	StopCapture() LoggerCapture
}

// The keys of the fields that loggerx adds to logrus's; see Fields in
// specs/user-api.md.
const (
	keyTime = "ts"
	keyLvl  = "lvl"
	keyMsg  = "msg"
	keyComp = "comp"
	keySrc  = "src"
)

// clashPrefix is the prefix of an extra key equal to a key of the Fields
// of specs/user-api.md, logrus's own; see extraKey.
const clashPrefix = "fields."

// reserved tells whether k is a key that an extra key never replaces: one
// of the Fields of specs/user-api.md, or logrus_error, which logrus would
// rename.
func reserved(k string) bool {
	switch k {
	case keyTime, keyLvl, keyMsg, keyComp, keySrc, logrus.FieldKeyLogrusError:
		return true
	}
	return false
}

// timestampFormat is the format of ts, with the milliseconds and the offset
// from UTC.
const timestampFormat = "2006-01-02T15:04:05.000-07:00"

// ----------------------------------------------------------------------------
// Dependencies

// deps holds what a tree takes from the outside world, so that the tests
// can replace it.
type deps struct {
	// stderr is the destination without a log file.
	stderr io.Writer
	// openFile opens a log file; see openLogFile.
	openFile func(path string, maxSize, maxBackups int) (io.WriteCloser, error)
	// exit ends the process, logrus's Logger.ExitFunc.
	exit func(code int)
	// now gives the time of the entries.
	now func() time.Time
}

func defaultDeps() deps {
	return deps{stderr: os.Stderr, openFile: openLogFile, exit: os.Exit, now: time.Now}
}

// ----------------------------------------------------------------------------
// Constructors

// NewRootLogger returns the root logger of a new tree, configured with cfg;
// see NewRootLogger in specs/user-api.md.
func NewRootLogger(cfg LoggerConfig) (Logger, *LoggerError) {
	return newRootLogger(cfg, defaultDeps())
}

func newRootLogger(cfg LoggerConfig, d deps) (Logger, *LoggerError) {
	if err := checkLevel(cfg.LogLevel); err != nil {
		return nil, err
	}
	if cfg.LogFileMaxSize < 0 {
		return nil, newError(LoggerErrorCodeInvalidConfig, "negative log file max size %d", cfg.LogFileMaxSize)
	}
	var file io.WriteCloser
	if cfg.LogFile != "" && cfg.LogFile != stderrLogFile {
		f, err := d.openFile(cfg.LogFile, cfg.LogFileMaxSize, clampBackupNum(cfg.LogFileMaxBackupNum))
		if err != nil {
			var pe *fs.PathError
			if errors.As(err, &pe) {
				err = pe.Err
			}
			return nil, newError(LoggerErrorCodeInvalidConfig, "cannot open the log file %s: %v", cfg.LogFile, err)
		}
		file = f
	}
	return newTree(cfg, file, nil, d).root(), nil
}

// NewDefaultRootLogger returns the root logger of a new tree, configured
// with the defaults of NewLoggerConfig; see NewDefaultRootLogger in
// specs/user-api.md.
func NewDefaultRootLogger() Logger {
	return newDefaultRootLogger(defaultDeps())
}

func newDefaultRootLogger(d deps) Logger {
	l, err := newRootLogger(NewLoggerConfig(), d)
	if err != nil {
		panic(err) // a bug of this package: the defaults are valid, and open no file
	}
	return l
}

// NewCaptureLogger returns the root logger of a new tree, configured with
// cfg but for its log file, whose entries go to a capture of maxSize bytes,
// 0 for no limit, until StopCapture. It checks only the fields of cfg that
// it uses, since it ignores those of the log file; see Testing Support in
// specs/user-api.md.
func NewCaptureLogger(cfg LoggerConfig, maxSize int) (Logger, *LoggerError) {
	return newCaptureLogger(cfg, maxSize, defaultDeps())
}

func newCaptureLogger(cfg LoggerConfig, maxSize int, d deps) (Logger, *LoggerError) {
	if err := checkLevel(cfg.LogLevel); err != nil {
		return nil, err
	}
	if maxSize < 0 {
		return nil, negativeMaxSize(maxSize)
	}
	return newTree(cfg, nil, newCaptureBuffer(maxSize), d).root(), nil
}

func checkLevel(level LogLevel) *LoggerError {
	if !level.valid() {
		return newError(LoggerErrorCodeInvalidConfig, "invalid log level %d", level)
	}
	return nil
}

func negativeMaxSize(maxSize int) *LoggerError {
	return newError(LoggerErrorCodeInvalidArgument, "negative maxSize %d", maxSize)
}

// ----------------------------------------------------------------------------
// Tree

// tree holds what the loggers of a tree share; see Child Loggers in
// specs/user-api.md. Its destination, the Out of its logrus.Logger, is the
// capture if any, else the log file if any, else stderr.
type tree struct {
	lg         *logrus.Logger
	value      func(v any) any // textValue or jsonValue
	disableSrc bool
	logFile    string
	stderr     io.Writer
	now        func() time.Time

	mu      sync.Mutex
	file    io.WriteCloser // mu; nil without a log file, and after Close
	capture *captureBuffer // mu; nil without a capture
}

func newTree(cfg LoggerConfig, file io.WriteCloser, capture *captureBuffer, d deps) *tree {
	t := &tree{
		value:      textValue,
		disableSrc: cfg.DisableSrcFile,
		logFile:    cfg.LogFile,
		stderr:     d.stderr,
		now:        d.now,
		file:       file,
		capture:    capture,
	}
	fieldMap := logrus.FieldMap{
		logrus.FieldKeyTime:  keyTime,
		logrus.FieldKeyLevel: keyLvl,
		logrus.FieldKeyMsg:   keyMsg,
	}
	var formatter logrus.Formatter = &logrus.TextFormatter{
		DisableColors:   true,
		FullTimestamp:   true,
		TimestampFormat: timestampFormat,
		FieldMap:        fieldMap,
	}
	if cfg.UseJSON {
		t.value = jsonValue
		formatter = &logrus.JSONFormatter{
			TimestampFormat:   timestampFormat,
			DisableHTMLEscape: true,
			FieldMap:          fieldMap,
		}
	}
	t.lg = &logrus.Logger{
		Out:       t.destinationLocked(),
		Formatter: formatter,
		Hooks:     make(logrus.LevelHooks),
		Level:     logrus.Level(cfg.LogLevel),
		ExitFunc:  d.exit,
	}
	return t
}

func (t *tree) root() *logger {
	return &logger{t: t}
}

// destinationLocked returns where the entries go; the caller holds mu.
func (t *tree) destinationLocked() io.Writer {
	switch {
	case t.capture != nil:
		return t.capture
	case t.file != nil:
		return t.file
	}
	return t.stderr
}

// ----------------------------------------------------------------------------
// Logger

// logger implements Logger: a component of a tree.
type logger struct {
	t    *tree
	comp string
}

var _ Logger = (*logger)(nil)

// Trace implements Logger. Each level method checks the level with
// logrus's IsLevelEnabled, an atomic read and a comparison, before
// anything else; see Performance in AGENTS.md.
func (l *logger) Trace(msg string, extra ...map[string]any) {
	if l.t.lg.IsLevelEnabled(logrus.TraceLevel) {
		l.log(logrus.TraceLevel, msg, extra)
	}
}

// Debug implements Logger.
func (l *logger) Debug(msg string, extra ...map[string]any) {
	if l.t.lg.IsLevelEnabled(logrus.DebugLevel) {
		l.log(logrus.DebugLevel, msg, extra)
	}
}

// Info implements Logger.
func (l *logger) Info(msg string, extra ...map[string]any) {
	if l.t.lg.IsLevelEnabled(logrus.InfoLevel) {
		l.log(logrus.InfoLevel, msg, extra)
	}
}

// Warning implements Logger.
func (l *logger) Warning(msg string, extra ...map[string]any) {
	if l.t.lg.IsLevelEnabled(logrus.WarnLevel) {
		l.log(logrus.WarnLevel, msg, extra)
	}
}

// Error implements Logger.
func (l *logger) Error(msg string, extra ...map[string]any) {
	if l.t.lg.IsLevelEnabled(logrus.ErrorLevel) {
		l.log(logrus.ErrorLevel, msg, extra)
	}
}

// Fatal implements Logger. It exits even if the level is disabled, as
// logrus's Entry.Fatal does, but through ExitFunc rather than logrus's
// Logger.Exit, which would first run the handlers that any code of the
// process registered with logrus.RegisterExitHandler: a tree shares
// nothing with the other users of logrus.
func (l *logger) Fatal(msg string, extra ...map[string]any) {
	if l.t.lg.IsLevelEnabled(logrus.FatalLevel) {
		l.log(logrus.FatalLevel, msg, extra)
	}
	l.t.lg.ExitFunc(1)
}

// Panic implements Logger. The panic level is always enabled, and
// logrus's Entry.Log panics after writing an entry at that level.
func (l *logger) Panic(msg string, extra ...map[string]any) {
	l.log(logrus.PanicLevel, msg, extra)
}

// log writes an entry of level, called by a level method of l, called by
// the user's code: the src field is the caller two frames up.
func (l *logger) log(level logrus.Level, msg string, extra []map[string]any) {
	t := l.t
	var ex map[string]any
	if len(extra) > 0 {
		ex = extra[0]
	}
	data := make(logrus.Fields, len(ex)+2)
	for k, v := range ex {
		data[extraKey(k, ex)] = t.value(v)
	}
	if l.comp != "" {
		data[keyComp] = l.comp
	}
	if !t.disableSrc {
		if _, file, line, ok := runtime.Caller(2); ok {
			data[keySrc] = filepath.Base(file) + ":" + strconv.Itoa(line)
		}
	}
	// Built rather than with WithFields, which copies Data again, and
	// rejects func values with a logrus_error field.
	e := &logrus.Entry{Logger: t.lg, Data: data, Time: t.now()}
	e.Log(level, msg)
}

// extraKey returns the key of the extra key k, of the map ex: k, or, if k
// is a reserved key, k prefixed with clashPrefix as many times as needed
// for a key that ex does not hold, so that no extra value replaces another,
// whatever the order of the map. logrus would prefix ts, lvl and msg once,
// and replace an extra key that holds the prefixed key already.
func extraKey(k string, ex map[string]any) string {
	if !reserved(k) {
		return k
	}
	for {
		k = clashPrefix + k
		if _, taken := ex[k]; !taken {
			return k
		}
	}
}

// ChildLogger implements Logger; see Child Loggers in specs/user-api.md.
func (l *logger) ChildLogger(comp string) Logger {
	return &logger{t: l.t, comp: childComp(l.comp, comp)}
}

// childComp returns the component of a child of a logger of component
// parent, given comp; see Child Loggers in specs/user-api.md.
func childComp(parent, comp string) string {
	if len(comp) == 0 || comp[0] != '+' {
		return comp
	}
	if parent == "" {
		return comp[1:]
	}
	return parent + "." + comp[1:]
}

// SetLevel implements Logger, through logrus's Logger.SetLevel, which the
// level methods read atomically.
func (l *logger) SetLevel(level LogLevel) *LoggerError {
	if !level.valid() {
		return newError(LoggerErrorCodeInvalidArgument, "invalid level %d", level)
	}
	l.t.lg.SetLevel(logrus.Level(level))
	return nil
}

// Close implements Logger. logrus's SetOutput waits for the entry being
// written, if any, so that the file is closed, outside mu, once no entry
// goes to it.
func (l *logger) Close() error {
	t := l.t
	t.mu.Lock()
	f := t.file
	t.file = nil
	t.lg.SetOutput(t.destinationLocked())
	t.mu.Unlock()
	if f == nil {
		return nil
	}
	if err := f.Close(); err != nil {
		return newError(LoggerErrorCodeCloseFailed, "cannot close the log file %s: %v", t.logFile, err)
	}
	return nil
}

// StartCapture implements Logger; see Testing Support in specs/user-api.md.
func (l *logger) StartCapture(maxSize int) *LoggerError {
	if maxSize < 0 {
		return negativeMaxSize(maxSize)
	}
	t := l.t
	t.mu.Lock()
	defer t.mu.Unlock()
	if t.capture != nil {
		return newError(LoggerErrorCodeCaptureActive, "the tree already has a capture")
	}
	t.capture = newCaptureBuffer(maxSize)
	t.lg.SetOutput(t.capture)
	return nil
}

// StopCapture implements Logger; see Testing Support in specs/user-api.md.
func (l *logger) StopCapture() LoggerCapture {
	t := l.t
	t.mu.Lock()
	c := t.capture
	t.capture = nil
	t.lg.SetOutput(t.destinationLocked())
	t.mu.Unlock()
	if c == nil {
		return LoggerCapture{}
	}
	return c.capture()
}
