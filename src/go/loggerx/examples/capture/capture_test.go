package main

import (
	"bytes"
	"strings"
	"testing"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

// hasFields tells whether line has every field of want, e.g. "lvl=warning":
// the test checks fields, not whole lines, since entries differ across
// languages.
func hasFields(line string, want ...string) bool {
	fields := strings.Fields(line)
	for _, w := range want {
		found := false
		for _, f := range fields {
			if f == w {
				found = true
				break
			}
		}
		if !found {
			return false
		}
	}
	return true
}

// TestGreeterCaptureLogger tests with the logger created by the test.
func TestGreeterCaptureLogger(t *testing.T) {
	log, err := loggerx.NewCaptureLogger(loggerx.NewLoggerConfig(), 0)
	if err != nil {
		t.Fatal(err)
	}
	NewGreeter(log.ChildLogger("greeter")).Greet("")
	capture := log.StopCapture()

	lines := strings.Split(strings.TrimSuffix(string(capture.Output), "\n"), "\n")
	if len(lines) != 1 {
		t.Fatalf("got %d lines, want 1: %q", len(lines), capture.Output)
	}
	if !hasFields(lines[0], "lvl=warning", "comp=greeter") {
		t.Errorf("got %q, want lvl=warning and comp=greeter", lines[0])
	}
	if capture.Dropped != 0 {
		t.Errorf("got Dropped %d, want 0", capture.Dropped)
	}
}

// TestGreeterStartCapture tests with the logger of the application, with a
// size limit.
func TestGreeterStartCapture(t *testing.T) {
	root, err := loggerx.NewRootLogger(loggerx.NewLoggerConfig())
	if err != nil {
		t.Fatal(err)
	}
	if err := root.StartCapture(200); err != nil {
		t.Fatal(err)
	}
	greeter := NewGreeter(root.ChildLogger("greeter"))
	for range 10 {
		greeter.Greet("name")
	}
	capture := root.StopCapture()

	if len(capture.Output) > 0 && !bytes.HasSuffix(capture.Output, []byte("\n")) {
		t.Errorf("got Output %q, want it to end with a newline", capture.Output)
	}
	if capture.Dropped <= 0 {
		t.Errorf("got Dropped %d, want more than 0", capture.Dropped)
	}
	if lines := bytes.Count(capture.Output, []byte("\n")); lines+capture.Dropped != 10 {
		t.Errorf("got %d lines and %d dropped, want 10 in all", lines, capture.Dropped)
	}
}
