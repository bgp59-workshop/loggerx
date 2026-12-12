// Command set-level sets the level of a running tree; see set-level in
// specs/examples.md.
package main

import (
	"fmt"
	"os"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

func main() {
	root, err := loggerx.NewRootLogger(loggerx.NewLoggerConfig())
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	log := root.ChildLogger("myapp")
	log.Debug("hidden")                                          // below info: not written
	if err := root.SetLevel(loggerx.LogLevelDebug); err != nil { // through the root
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	log.Debug("shown")                      // a child created before
	err = log.SetLevel(loggerx.LogLevel(7)) // through a child; 7 is not a LogLevel
	if err == nil {
		fmt.Fprintln(os.Stderr, "want an error, got none")
		os.Exit(1)
	}
	fmt.Println(err.Error())
	log.Debug("still shown") // the level is unchanged
}
