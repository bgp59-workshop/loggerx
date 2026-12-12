// Command capture holds code that logs, Greeter, which capture_test.go
// tests with the Testing Support of specs/user-api.md; see capture in
// specs/examples.md.
package main

import (
	"fmt"
	"os"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

// Greeter is the code under test.
type Greeter struct {
	log loggerx.Logger
}

// NewGreeter returns a Greeter that logs through logger.
func NewGreeter(logger loggerx.Logger) *Greeter {
	return &Greeter{log: logger}
}

// Greet logs a greeting of name, or a warning if name is empty.
func (g *Greeter) Greet(name string) {
	if name == "" {
		g.log.Warning("empty name")
	} else {
		g.log.Info("hello", map[string]any{"name": name})
	}
}

func main() {
	root, err := loggerx.NewRootLogger(loggerx.NewLoggerConfig())
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	greeter := NewGreeter(root.ChildLogger("greeter"))
	greeter.Greet("world")
	greeter.Greet("")
}
