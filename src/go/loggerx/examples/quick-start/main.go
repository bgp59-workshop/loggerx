// Command quick-start is the Quick Start of specs/user-api.md, writing to
// stderr; see quick-start in specs/examples.md.
package main

import (
	"fmt"
	"os"
	"time"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

func main() {
	root, err := loggerx.NewRootLogger(loggerx.NewLoggerConfig()) // plain text to stderr
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	log := root.ChildLogger("myapp")
	log.Info("started", map[string]any{"version": "1.2.0"})
	db := log.ChildLogger("+db")
	db.Warning("slow query", map[string]any{"table": "items", "duration": 1500 * time.Millisecond})
	if err := root.Close(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
