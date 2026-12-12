// Command levels calls every level method, and recovers from Panic; see
// levels in specs/examples.md.
package main

import (
	"errors"
	"fmt"
	"os"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

func main() {
	cfg := loggerx.NewLoggerConfig()
	cfg.LogLevel = loggerx.LogLevelTrace
	root, err := loggerx.NewRootLogger(cfg)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	log := root.ChildLogger("levels")
	log.Trace("trace")
	log.Debug("debug")
	log.Info("info")
	log.Warning("warning")
	log.Error("error", map[string]any{"err": errors.New("boom")})
	recovered := panicAndRecover(log)
	// Go panics with the *logrus.Entry of the entry written.
	fmt.Printf("recovered: %T\n", recovered)
	// Not Fatal: it would exit with status 1.
}

// panicAndRecover calls log.Panic, and returns the value recovered.
func panicAndRecover(log loggerx.Logger) (recovered any) {
	defer func() { recovered = recover() }()
	log.Panic("panic")
	return nil
}
