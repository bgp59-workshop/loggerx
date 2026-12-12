package logger

import (
	"testing"
)

// entryTestCase writes one entry, through a child of comps under a root,
// and checks the line written.
type entryTestCase struct {
	name    string
	desc    string
	useJSON bool
	level   LogLevel // of the tree; 0 for LogLevelInfo
	comps   []string // ChildLogger calls from the root
	call    LogLevel // the level method called
	msg     string
	extra   []map[string]any
	want    string // "" for no entry
}

// callLevel calls the level method of level.
func callLevel(l Logger, level LogLevel, msg string, extra ...map[string]any) {
	switch level {
	case LogLevelTrace:
		l.Trace(msg, extra...)
	case LogLevelDebug:
		l.Debug(msg, extra...)
	case LogLevelInfo:
		l.Info(msg, extra...)
	case LogLevelWarning:
		l.Warning(msg, extra...)
	case LogLevelError:
		l.Error(msg, extra...)
	case LogLevelFatal:
		l.Fatal(msg, extra...)
	}
}

func runEntryTest(t *testing.T, tc entryTestCase) {
	t.Helper()
	env := newTestEnv()
	cfg := NewLoggerConfig()
	cfg.UseJSON = tc.useJSON
	cfg.DisableSrcFile = true // src: see TestSrc
	if tc.level != 0 {
		cfg.LogLevel = tc.level
	}
	var l Logger
	l, err := newRootLogger(cfg, env.deps())
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range tc.comps {
		l = l.ChildLogger(c)
	}
	callLevel(l, tc.call, tc.msg, tc.extra...)
	want := tc.want
	if want != "" {
		want += "\n"
	}
	if got := env.stderr.String(); got != want {
		t.Errorf("%s:\n got: %q\nwant: %q", tc.desc, got, want)
	}
}

func TestEntry(t *testing.T) {
	for _, tc := range entryTestCases {
		t.Run(tc.name, func(t *testing.T) { runEntryTest(t, tc) })
	}
}
