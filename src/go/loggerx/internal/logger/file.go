package logger

import (
	"io"
	"os"

	"gopkg.in/natefinch/lumberjack.v2"
)

// openLogFile opens the log file at path, rotated at maxSize bytes with
// maxBackups older files, as Log File in specs/user-api.md describes; it is
// the production openFile of deps.
//
// lumberjack opens the file at the first entry, and creates its directory if
// missing, so that the file is opened here first: a file that cannot be
// opened, or whose directory is missing, is an error of NewRootLogger.
// lumberjack reads a MaxSize of 0 as 100MB, so that without rotation the
// log is the opened *os.File itself.
func openLogFile(path string, maxSize, maxBackups int) (io.WriteCloser, error) {
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_APPEND|os.O_CREATE, 0o644)
	if err != nil {
		return nil, err
	}
	if maxSize == 0 {
		return f, nil
	}
	if err := f.Close(); err != nil {
		return nil, err
	}
	return &lumberjack.Logger{
		Filename:   path,
		MaxSize:    megabytes(maxSize),
		MaxBackups: maxBackups,
	}, nil
}

// megabytes returns size, in bytes, rounded up to whole megabytes, the unit
// of lumberjack's MaxSize.
func megabytes(size int) int {
	mb := size / megabyte
	if size%megabyte != 0 {
		mb++
	}
	return mb
}
