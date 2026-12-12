package logger

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"runtime"
	"strings"
	"sync"
	"sync/atomic"
	"testing"

	"github.com/sirupsen/logrus"
)

// newTestRoot returns a root at level, without src, writing to env's
// stderr, or to env's file if logFile is not empty.
func newTestRoot(t *testing.T, env *testEnv, level LogLevel, logFile string) Logger {
	t.Helper()
	cfg := NewLoggerConfig()
	cfg.LogLevel = level
	cfg.DisableSrcFile = true
	cfg.LogFile = logFile
	l, err := newRootLogger(cfg, env.deps())
	if err != nil {
		t.Fatal(err)
	}
	return l
}

func line(level, msg string) string {
	return fmt.Sprintf("ts=%q lvl=%s msg=%s\n", fixedTS, level, msg)
}

func wantCode(t *testing.T, err *LoggerError, want LoggerErrorCode) {
	t.Helper()
	if err == nil {
		t.Fatalf("got no error, want code %d", want)
	}
	if err.Code != want {
		t.Fatalf("got %v, want code %d", err, want)
	}
}

// ----------------------------------------------------------------------------
// Constructors

type newRootLoggerTestCase struct {
	name       string
	desc       string
	cfg        func(*LoggerConfig)
	openErr    error
	wantOpened []string
	wantErr    string // Error(), "" for success
}

func TestNewRootLogger(t *testing.T) {
	cases := []newRootLoggerTestCase{
		{
			name: "defaults",
			desc: "the defaults write to stderr, and open no file",
			cfg:  func(*LoggerConfig) {},
		},
		{
			name: "emptyLogFile",
			desc: "an empty LogFile stands for stderr",
			cfg:  func(c *LoggerConfig) { c.LogFile = "" },
		},
		{
			name:       "logFile",
			desc:       "a path is opened",
			cfg:        func(c *LoggerConfig) { c.LogFile = "/var/log/app.log" },
			wantOpened: []string{"/var/log/app.log"},
		},
		{
			name:    "invalidLevel",
			desc:    "a level that is not a LogLevel",
			cfg:     func(c *LoggerConfig) { c.LogLevel = 7 },
			wantErr: "LOGGER_ERROR_CODE_INVALID_CONFIG: invalid log level 7",
		},
		{
			name:    "negativeMaxSize",
			desc:    "a negative LogFileMaxSize, even without a log file",
			cfg:     func(c *LoggerConfig) { c.LogFileMaxSize = -1 },
			wantErr: "LOGGER_ERROR_CODE_INVALID_CONFIG: negative log file max size -1",
		},
		{
			name:       "openFails",
			desc:       "a log file that cannot be opened, with the reason of the *fs.PathError",
			cfg:        func(c *LoggerConfig) { c.LogFile = "/var/log/app.log" },
			openErr:    &fs.PathError{Op: "open", Path: "/var/log/app.log", Err: fs.ErrPermission},
			wantOpened: []string{"/var/log/app.log"},
			wantErr:    "LOGGER_ERROR_CODE_INVALID_CONFIG: cannot open the log file /var/log/app.log: permission denied",
		},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			env := newTestEnv()
			env.openErr = tc.openErr
			cfg := NewLoggerConfig()
			tc.cfg(&cfg)
			l, err := newRootLogger(cfg, env.deps())
			if fmt.Sprint(env.opened) != fmt.Sprint(tc.wantOpened) {
				t.Errorf("%s: opened %v, want %v", tc.desc, env.opened, tc.wantOpened)
			}
			if tc.wantErr != "" {
				if err == nil || err.Error() != tc.wantErr || l != nil {
					t.Errorf("%s:\n got: %v, %v\nwant: nil, %s", tc.desc, l, err, tc.wantErr)
				}
				return
			}
			if err != nil || l == nil {
				t.Fatalf("%s: got %v, %v, want a logger", tc.desc, l, err)
			}
		})
	}
}

// TestNewDefaultRootLogger checks that the root has the defaults: plain text
// to stderr, with src, at level info, and no file opened.
func TestNewDefaultRootLogger(t *testing.T) {
	env := newTestEnv()
	l := newDefaultRootLogger(env.deps())
	l.Debug("hidden")
	l.Info("shown")
	got := env.stderr.String()
	if want := fmt.Sprintf("ts=%q lvl=info msg=shown src=", fixedTS); !strings.HasPrefix(got, want) || strings.Count(got, "\n") != 1 {
		t.Errorf("got %q, want one line starting with %q", got, want)
	}
	if len(env.opened) != 0 {
		t.Errorf("opened %v, want no file", env.opened)
	}
}

type newCaptureLoggerTestCase struct {
	name    string
	desc    string
	cfg     func(*LoggerConfig)
	maxSize int
	wantErr string // Error(), "" for success
}

func TestNewCaptureLogger(t *testing.T) {
	cases := []newCaptureLoggerTestCase{
		{
			name: "logFileIgnored",
			desc: "the fields of the log file are ignored, even invalid",
			cfg:  func(c *LoggerConfig) { c.LogFile, c.LogFileMaxSize = "/var/log/app.log", -1 },
		},
		{
			name:    "invalidLevel",
			desc:    "a level that is not a LogLevel",
			cfg:     func(c *LoggerConfig) { c.LogLevel = -1 },
			wantErr: "LOGGER_ERROR_CODE_INVALID_CONFIG: invalid log level -1",
		},
		{
			name:    "negativeMaxSize",
			desc:    "a negative maxSize",
			cfg:     func(*LoggerConfig) {},
			maxSize: -1,
			wantErr: "LOGGER_ERROR_CODE_INVALID_ARGUMENT: negative maxSize -1",
		},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			env := newTestEnv()
			cfg := NewLoggerConfig()
			cfg.DisableSrcFile = true
			tc.cfg(&cfg)
			l, err := newCaptureLogger(cfg, tc.maxSize, env.deps())
			if len(env.opened) != 0 {
				t.Errorf("%s: opened %v, want none", tc.desc, env.opened)
			}
			if tc.wantErr != "" {
				if err == nil || err.Error() != tc.wantErr || l != nil {
					t.Errorf("%s:\n got: %v, %v\nwant: nil, %s", tc.desc, l, err, tc.wantErr)
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			l.Info("captured")
			c := l.StopCapture()
			l.Info("after")
			if string(c.Output) != line("info", "captured") || c.Dropped != 0 {
				t.Errorf("%s: got capture %q, %d, want %q, 0", tc.desc, c.Output, c.Dropped, line("info", "captured"))
			}
			if got, want := env.stderr.String(), line("info", "after"); got != want {
				t.Errorf("%s: got stderr %q, want %q", tc.desc, got, want)
			}
		})
	}
}

// ----------------------------------------------------------------------------
// Logger

func TestSrc(t *testing.T) {
	for _, useJSON := range []bool{false, true} {
		env := newTestEnv()
		cfg := NewLoggerConfig()
		cfg.UseJSON = useJSON
		l, err := newRootLogger(cfg, env.deps())
		if err != nil {
			t.Fatal(err)
		}
		_, _, lineNum, _ := runtime.Caller(0)
		l.ChildLogger("c").Info("m") // the line after runtime.Caller
		want := fmt.Sprintf(`src="logger_test.go:%d"`, lineNum+1)
		if useJSON {
			want = fmt.Sprintf(`"src":"logger_test.go:%d"`, lineNum+1)
		}
		if got := env.stderr.String(); !strings.Contains(got, want) {
			t.Errorf("useJSON %v: got %q, want it to contain %s", useJSON, got, want)
		}
	}
}

func TestSetLevel(t *testing.T) {
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelInfo, "")
	child := root.ChildLogger("c").ChildLogger("+d")
	child.Debug("hidden")
	if err := root.SetLevel(LogLevelDebug); err != nil {
		t.Fatal(err)
	}
	child.Debug("shown")
	wantCode(t, child.SetLevel(7), LoggerErrorCodeInvalidArgument)
	wantCode(t, child.SetLevel(-1), LoggerErrorCodeInvalidArgument)
	root.Debug("still")
	if err := child.SetLevel(LogLevelWarning); err != nil {
		t.Fatal(err)
	}
	root.Info("hidden")
	want := fmt.Sprintf("ts=%q lvl=debug msg=shown comp=c.d\n", fixedTS) + line("debug", "still")
	if got := env.stderr.String(); got != want {
		t.Errorf("\n got: %q\nwant: %q", got, want)
	}
}

func TestClose(t *testing.T) {
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelInfo, "/var/log/app.log")
	root.Info("to_file")
	if err := root.ChildLogger("c").Close(); err != nil {
		t.Fatalf("got %v, want nil", err)
	}
	root.Info("to_stderr")
	if err := root.Close(); err != nil {
		t.Fatalf("second Close: got %v, want nil", err)
	}
	if got, closed := env.file.snapshot(); got != line("info", "to_file") || !closed {
		t.Errorf("file: got %q, closed %v, want %q, closed", got, closed, line("info", "to_file"))
	}
	if got := env.stderr.String(); got != line("info", "to_stderr") {
		t.Errorf("stderr: got %q, want %q", got, line("info", "to_stderr"))
	}
}

func TestCloseFails(t *testing.T) {
	env := newTestEnv()
	env.file.closeErr = errors.New("disk full")
	root := newTestRoot(t, env, LogLevelInfo, "/var/log/app.log")
	err := root.Close()
	var lerr *LoggerError
	if !errors.As(err, &lerr) || lerr.Code != LoggerErrorCodeCloseFailed {
		t.Fatalf("got %v, want a *LoggerError of code CLOSE_FAILED", err)
	}
	if want := "LOGGER_ERROR_CODE_CLOSE_FAILED: cannot close the log file /var/log/app.log: disk full"; err.Error() != want {
		t.Errorf("got %q, want %q", err.Error(), want)
	}
	root.Info("to_stderr")
	if got := env.stderr.String(); got != line("info", "to_stderr") {
		t.Errorf("stderr after a failed Close: got %q, want %q", got, line("info", "to_stderr"))
	}
}

func TestCloseWithoutFile(t *testing.T) {
	root := newTestRoot(t, newTestEnv(), LogLevelInfo, "")
	if err := root.Close(); err != nil {
		t.Errorf("got %#v, want a true nil", err)
	}
}

func TestCapture(t *testing.T) {
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelInfo, "/var/log/app.log")
	child := root.ChildLogger("c")
	if c := child.StopCapture(); c.Output != nil || c.Dropped != 0 {
		t.Errorf("StopCapture without a capture: got %+v, want empty", c)
	}
	wantCode(t, child.StartCapture(-1), LoggerErrorCodeInvalidArgument)
	if err := child.StartCapture(0); err != nil {
		t.Fatal(err)
	}
	wantCode(t, root.StartCapture(0), LoggerErrorCodeCaptureActive)
	root.Info("one")
	if err := child.SetLevel(LogLevelDebug); err != nil {
		t.Fatal(err)
	}
	root.Debug("two")
	c := root.StopCapture()
	root.Info("three")
	if want := line("info", "one") + line("debug", "two"); string(c.Output) != want || c.Dropped != 0 {
		t.Errorf("capture: got %q, %d, want %q, 0", c.Output, c.Dropped, want)
	}
	if got, _ := env.file.snapshot(); got != line("info", "three") {
		t.Errorf("file after StopCapture: got %q, want %q", got, line("info", "three"))
	}
}

func TestCaptureMaxSize(t *testing.T) {
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelInfo, "")
	one := line("info", "m")
	// Room for 2 entries and a half: the third does not fit, nor any after.
	if err := root.StartCapture(len(one) * 5 / 2); err != nil {
		t.Fatal(err)
	}
	root.Info("m")
	root.Info("m")
	root.Info("m")
	root.Info("x") // shorter, but dropped too
	c := root.StopCapture()
	if string(c.Output) != one+one || c.Dropped != 2 {
		t.Errorf("got %q, %d, want %q, 2", c.Output, c.Dropped, one+one)
	}
}

func TestCloseDuringCapture(t *testing.T) {
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelInfo, "/var/log/app.log")
	if err := root.StartCapture(0); err != nil {
		t.Fatal(err)
	}
	if err := root.Close(); err != nil {
		t.Fatal(err)
	}
	root.Info("captured")
	c := root.StopCapture()
	root.Info("to_stderr")
	if string(c.Output) != line("info", "captured") {
		t.Errorf("capture: got %q, want %q", c.Output, line("info", "captured"))
	}
	if got, closed := env.file.snapshot(); got != "" || !closed {
		t.Errorf("file: got %q, closed %v, want empty, closed", got, closed)
	}
	if got := env.stderr.String(); got != line("info", "to_stderr") {
		t.Errorf("stderr: got %q, want %q", got, line("info", "to_stderr"))
	}
}

// TestFatalSkipsExitHandlers checks that Fatal does not run the handlers
// that other code of the process registered with logrus. The registration
// is process-wide and lasts: the handler only records that it ran.
func TestFatalSkipsExitHandlers(t *testing.T) {
	var ran atomic.Bool
	logrus.RegisterExitHandler(func() { ran.Store(true) })
	env := newTestEnv()
	newTestRoot(t, env, LogLevelInfo, "").Fatal("bye")
	if ran.Load() {
		t.Error("Fatal ran a logrus exit handler of other code")
	}
	if got := env.exit.snapshot(); fmt.Sprint(got) != "[1]" {
		t.Errorf("got exit codes %v, want [1]", got)
	}
}

func TestFatal(t *testing.T) {
	for _, level := range []LogLevel{LogLevelInfo, LogLevelPanic} {
		env := newTestEnv()
		root := newTestRoot(t, env, level, "")
		root.Fatal("bye")
		want := ""
		if level != LogLevelPanic {
			want = line("fatal", "bye")
		}
		if got := env.stderr.String(); got != want {
			t.Errorf("level %d: got %q, want %q", level, got, want)
		}
		if got := env.exit.snapshot(); fmt.Sprint(got) != "[1]" {
			t.Errorf("level %d: got exit codes %v, want [1]", level, got)
		}
	}
}

func TestPanic(t *testing.T) {
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelPanic, "")
	recovered := func() (r any) {
		defer func() { r = recover() }()
		root.Panic("boom")
		return nil
	}()
	e, ok := recovered.(*logrus.Entry)
	if !ok || e.Message != "boom" {
		t.Errorf("got %#v, want a *logrus.Entry with the message boom", recovered)
	}
	if got := env.stderr.String(); got != line("panic", "boom") {
		t.Errorf("got %q, want %q", got, line("panic", "boom"))
	}
}

// TestConcurrent checks, under -race, that concurrent entries never
// interleave, while the tree's settings change.
func TestConcurrent(t *testing.T) {
	const goroutines, entries = 8, 200
	env := newTestEnv()
	root := newTestRoot(t, env, LogLevelInfo, "")
	if err := root.StartCapture(0); err != nil {
		t.Fatal(err)
	}
	var wg sync.WaitGroup
	for g := range goroutines {
		wg.Add(1)
		go func() {
			defer wg.Done()
			l := root.ChildLogger(fmt.Sprint("g", g))
			for i := range entries {
				l.Info("m", map[string]any{"i": i})
			}
		}()
	}
	wg.Add(1)
	go func() {
		defer wg.Done()
		for range entries {
			if err := root.SetLevel(LogLevelDebug); err != nil {
				t.Error(err)
				return
			}
			_ = root.StartCapture(0) // CAPTURE_ACTIVE: unchanged
			_ = root.Close()
		}
	}()
	wg.Wait()
	c := root.StopCapture()
	lines := strings.Split(strings.TrimSuffix(string(c.Output), "\n"), "\n")
	if len(lines) != goroutines*entries {
		t.Fatalf("got %d lines, want %d", len(lines), goroutines*entries)
	}
	for _, l := range lines {
		if !strings.HasPrefix(l, `ts="`) || strings.Count(l, "ts=") != 1 {
			t.Fatalf("interleaved line %q", l)
		}
	}
}

// ----------------------------------------------------------------------------
// Errors

func TestLoggerErrorError(t *testing.T) {
	cases := map[LoggerErrorCode]string{
		LoggerErrorCodeInvalidConfig:   "LOGGER_ERROR_CODE_INVALID_CONFIG: t",
		LoggerErrorCodeCloseFailed:     "LOGGER_ERROR_CODE_CLOSE_FAILED: t",
		LoggerErrorCodeCaptureActive:   "LOGGER_ERROR_CODE_CAPTURE_ACTIVE: t",
		LoggerErrorCodeInvalidArgument: "LOGGER_ERROR_CODE_INVALID_ARGUMENT: t",
		9:                              "LOGGER_ERROR_CODE(9): t",
	}
	for code, want := range cases {
		if got := (&LoggerError{Code: code, Text: "t"}).Error(); got != want {
			t.Errorf("got %q, want %q", got, want)
		}
	}
}

// ----------------------------------------------------------------------------
// Performance

// BenchmarkDisabled measures a disabled entry: the level check only.
func BenchmarkDisabled(b *testing.B) {
	l, err := newRootLogger(NewLoggerConfig(), deps{stderr: os.Stderr})
	if err != nil {
		b.Fatal(err)
	}
	child := l.ChildLogger("c")
	b.ReportAllocs()
	for range b.N {
		child.Debug("hidden")
	}
}
