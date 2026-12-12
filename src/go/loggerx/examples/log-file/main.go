// Command log-file writes a rotated log file; see log-file in
// specs/examples.md.
package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run() error {
	dir, err := os.MkdirTemp("", "loggerx-log-file-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(dir)

	cfg := loggerx.NewLoggerConfig()
	cfg.LogFile = filepath.Join(dir, "app.log")
	cfg.LogFileMaxSize = 1048576 // 1MB, Go's smallest size
	cfg.LogFileMaxBackupNum = 2
	root, lerr := loggerx.NewRootLogger(cfg)
	if lerr != nil {
		return lerr
	}
	log := root.ChildLogger("myapp")
	pad := strings.Repeat("x", 1000)
	for i := 1; i <= 3000; i++ {
		log.Info("filler", map[string]any{"i": i, "pad": pad})
	}
	if err := root.Close(); err != nil {
		return err
	}

	// lumberjack deletes the extra backups in a goroutine that Close does
	// not wait for.
	var entries []os.DirEntry
	for deadline := time.Now().Add(time.Second); ; time.Sleep(10 * time.Millisecond) {
		if entries, err = os.ReadDir(dir); err != nil {
			return err
		}
		if len(entries) <= 3 || time.Now().After(deadline) {
			break
		}
	}
	for _, e := range entries { // sorted by name
		info, err := e.Info()
		if err != nil {
			return err
		}
		fmt.Println(e.Name(), info.Size())
	}
	return nil
}
