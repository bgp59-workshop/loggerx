// Command child-loggers shows a library that takes its logger from its
// user; see child-loggers in specs/examples.md.
package main

import (
	"fmt"
	"os"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

// Client stands for a library that logs through the logger its user gives
// it, if any.
type Client struct {
	log loggerx.Logger // nil: no log
}

// NewClient returns a Client that logs through a +client child of logger,
// or does not log if logger is nil.
func NewClient(logger loggerx.Logger) *Client {
	c := &Client{}
	if logger != nil {
		c.log = logger.ChildLogger("+client")
	}
	return c
}

// Get logs the url.
func (c *Client) Get(url string) {
	if c.log != nil {
		c.log.Info("get", map[string]any{"url": url})
	}
}

func main() {
	root, err := loggerx.NewRootLogger(loggerx.NewLoggerConfig())
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	NewClient(root.ChildLogger("somelib")).Get("http://a") // comp=somelib.client
	NewClient(root.ChildLogger("other")).Get("http://b")   // comp=other.client
	NewClient(nil).Get("http://c")                         // no entry
}
