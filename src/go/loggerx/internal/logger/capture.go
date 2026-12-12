package logger

import (
	"bytes"
	"sync"
)

// LoggerCapture is what a capture holds when it ends; see Testing Support
// in specs/user-api.md.
type LoggerCapture struct {
	// Output holds the entries captured, whole, one per line, in the order
	// they were written. It belongs to the caller.
	Output []byte
	// Dropped is the number of entries that did not fit in the capture's
	// maxSize.
	Dropped int
}

// captureBuffer is the io.Writer that a tree's logrus.Logger writes to
// during a capture; see Testing Support in specs/user-api.md. logrus writes
// each entry with a single Write, so that a Write is an entry.
type captureBuffer struct {
	maxSize int // 0 for no limit

	mu      sync.Mutex
	buf     bytes.Buffer // mu
	dropped int          // mu
}

func newCaptureBuffer(maxSize int) *captureBuffer {
	return &captureBuffer{maxSize: maxSize}
}

// Write appends the entry p, unless it does not fit in maxSize, or an
// earlier entry did not, so that the output is the start of the log.
func (c *captureBuffer) Write(p []byte) (int, error) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.dropped > 0 || (c.maxSize > 0 && c.buf.Len()+len(p) > c.maxSize) {
		c.dropped++
	} else {
		c.buf.Write(p)
	}
	return len(p), nil
}

// capture returns what the buffer holds; the buffer is not used afterwards.
func (c *captureBuffer) capture() LoggerCapture {
	c.mu.Lock()
	defer c.mu.Unlock()
	return LoggerCapture{Output: c.buf.Bytes(), Dropped: c.dropped}
}
