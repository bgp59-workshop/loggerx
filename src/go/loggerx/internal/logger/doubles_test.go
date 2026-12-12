package logger

import (
	"bytes"
	"errors"
	"io"
	"sync"
	"time"
)

// fixedTime is the time of every entry in the tests: a fixed time zone keeps
// ts the same wherever the tests run.
var fixedTime = time.Date(2026, 12, 5, 11, 11, 12, 345_000_000, time.FixedZone("", 3600))

const fixedTS = "2026-12-05T11:11:12.345+01:00"

// spyFile is a log file that records what is written to it, and whether it
// was closed; Close returns closeErr.
type spyFile struct {
	closeErr error

	mu     sync.Mutex
	buf    bytes.Buffer // mu
	closed bool         // mu
}

func (f *spyFile) Write(p []byte) (int, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.closed {
		return 0, errors.New("write to a closed file")
	}
	return f.buf.Write(p)
}

func (f *spyFile) Close() error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.closed = true
	return f.closeErr
}

func (f *spyFile) snapshot() (string, bool) {
	f.mu.Lock()
	defer f.mu.Unlock()
	return f.buf.String(), f.closed
}

// spyExit records the codes that exit is called with.
type spyExit struct {
	mu    sync.Mutex
	codes []int // mu
}

func (e *spyExit) exit(code int) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.codes = append(e.codes, code)
}

func (e *spyExit) snapshot() []int {
	e.mu.Lock()
	defer e.mu.Unlock()
	return append([]int(nil), e.codes...)
}

// syncBuffer is a stderr that the race detector accepts reading while the
// tree may write.
type syncBuffer struct {
	mu  sync.Mutex
	buf bytes.Buffer // mu
}

func (b *syncBuffer) Write(p []byte) (int, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.Write(p)
}

func (b *syncBuffer) String() string {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.String()
}

// testEnv holds the test doubles of a tree's deps.
type testEnv struct {
	stderr  *syncBuffer
	file    *spyFile // returned by openFile, unless openErr
	openErr error
	exit    *spyExit
	opened  []string // the paths openFile was called with
}

func newTestEnv() *testEnv {
	return &testEnv{stderr: &syncBuffer{}, file: &spyFile{}, exit: &spyExit{}}
}

func (e *testEnv) deps() deps {
	return deps{
		stderr: e.stderr,
		openFile: func(path string, _, _ int) (io.WriteCloser, error) {
			e.opened = append(e.opened, path)
			if e.openErr != nil {
				return nil, e.openErr
			}
			return e.file, nil
		},
		exit: e.exit.exit,
		now:  func() time.Time { return fixedTime },
	}
}
