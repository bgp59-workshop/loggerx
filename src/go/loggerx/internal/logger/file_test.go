package logger

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"testing"

	"gopkg.in/natefinch/lumberjack.v2"
)

func TestOpenLogFile(t *testing.T) {
	dir := t.TempDir()

	if _, err := openLogFile(filepath.Join(dir, "missing", "app.log"), 0, 1); !errors.Is(err, fs.ErrNotExist) {
		t.Errorf("missing directory: got %v, want fs.ErrNotExist", err)
	}

	path := filepath.Join(dir, "plain.log")
	w, err := openLogFile(path, 0, 1)
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := w.(*os.File); !ok {
		t.Errorf("without rotation: got %T, want *os.File", w)
	}
	if err := w.Close(); err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(path); err != nil {
		t.Errorf("the file is not created: %v", err)
	}

	w, err = openLogFile(filepath.Join(dir, "rotated.log"), megabyte+1, 3)
	if err != nil {
		t.Fatal(err)
	}
	lj, ok := w.(*lumberjack.Logger)
	if !ok || lj.MaxSize != 2 || lj.MaxBackups != 3 || lj.LocalTime || lj.Compress {
		t.Errorf("with rotation: got %#v, want a lumberjack.Logger of 2MB and 3 backups", w)
	}
}

func TestMegabytes(t *testing.T) {
	cases := map[int]int{1: 1, megabyte: 1, megabyte + 1: 2, 10 * megabyte: 10}
	for size, want := range cases {
		if got := megabytes(size); got != want {
			t.Errorf("megabytes(%d): got %d, want %d", size, got, want)
		}
	}
}
