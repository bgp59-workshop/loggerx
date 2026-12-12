package loggerx_test

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

// printWithoutTS prints the entries of output without their ts field, which
// changes at every run.
func printWithoutTS(output []byte) {
	for _, line := range strings.SplitAfter(string(output), "\n") {
		if line == "" {
			continue
		}
		if strings.HasPrefix(line, "{") {
			var entry map[string]any
			if err := json.Unmarshal([]byte(line), &entry); err != nil {
				panic(err)
			}
			delete(entry, "ts")
			b, _ := json.Marshal(entry) // sorted keys, as logrus writes them
			fmt.Println(string(b))
			continue
		}
		_, rest, _ := strings.Cut(line, " ")
		fmt.Print(rest)
	}
}

// newExampleLogger returns a root logger whose entries go to a capture,
// without the src field, so that the examples can print their entries.
func newExampleLogger(cfg loggerx.LoggerConfig) loggerx.Logger {
	cfg.DisableSrcFile = true
	root, err := loggerx.NewCaptureLogger(cfg, 0)
	if err != nil {
		panic(err)
	}
	return root
}

// The program creates a root logger at startup, logs through child loggers
// of it, and closes it at exit.
func Example() {
	root, err := loggerx.NewRootLogger(loggerx.NewLoggerConfig()) // plain text to stderr
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	defer root.Close()

	log := root.ChildLogger("myapp")
	log.Info("started", map[string]any{"version": "1.2.0"})

	db := log.ChildLogger("+db")
	db.Warning("slow query", map[string]any{"table": "items", "duration": 1500 * time.Millisecond})
}

func ExampleLogger_childLogger() {
	root := newExampleLogger(loggerx.NewLoggerConfig())

	root.Info("from the root")       // no comp
	app := root.ChildLogger("myapp") // comp=myapp
	app.Info("from the app")
	app.ChildLogger("+db").Info("from the db")        // comp=myapp.db
	app.ChildLogger("somelib").Info("from a library") // comp=somelib

	printWithoutTS(root.StopCapture().Output)
	// Output:
	// lvl=info msg="from the root"
	// lvl=info msg="from the app" comp=myapp
	// lvl=info msg="from the db" comp=myapp.db
	// lvl=info msg="from a library" comp=somelib
}

func ExampleLogger_extra() {
	root := newExampleLogger(loggerx.NewLoggerConfig())
	log := root.ChildLogger("myapp")

	log.Error("request failed", map[string]any{
		"err":     errors.New("connection refused"),
		"attempt": 3,
		"elapsed": 1500 * time.Millisecond,
		"url":     "http://db-1/items",
	})

	printWithoutTS(root.StopCapture().Output)
	// Output:
	// lvl=error msg="request failed" attempt=3 comp=myapp elapsed=1.5s err="connection refused" url="http://db-1/items"
}

func ExampleLogger_setLevel() {
	root := newExampleLogger(loggerx.NewLoggerConfig())
	log := root.ChildLogger("myapp")

	log.Debug("hidden") // below the default level, info
	if err := root.SetLevel(loggerx.LogLevelDebug); err != nil {
		fmt.Println(err)
	}
	log.Debug("shown") // a child created before SetLevel

	err := log.SetLevel(loggerx.LogLevel(7))
	fmt.Println(err.Code == loggerx.LoggerErrorCodeInvalidArgument, err)

	printWithoutTS(root.StopCapture().Output)
	// Output:
	// true LOGGER_ERROR_CODE_INVALID_ARGUMENT: invalid level 7
	// lvl=debug msg=shown comp=myapp
}

func ExampleLogger_startCapture() {
	// The logger of the application, e.g. created at its startup.
	cfg := loggerx.NewLoggerConfig()
	cfg.DisableSrcFile = true
	root, err := loggerx.NewRootLogger(cfg)
	if err != nil {
		fmt.Println(err)
		return
	}
	log := root.ChildLogger("greeter")

	// The test: at most 200 bytes, room for two entries of about 80.
	if err := root.StartCapture(200); err != nil {
		fmt.Println(err)
		return
	}
	for _, name := range []string{"ann", "bob", "cid"} {
		log.Info("hello", map[string]any{"name": name})
	}
	capture := root.StopCapture() // back to stderr

	printWithoutTS(capture.Output)
	fmt.Println("dropped:", capture.Dropped)
	// Output:
	// lvl=info msg=hello comp=greeter name=ann
	// lvl=info msg=hello comp=greeter name=bob
	// dropped: 1
}

// A program that needs no configuration has no error to check.
func ExampleNewDefaultRootLogger() {
	root := loggerx.NewDefaultRootLogger() // plain text to stderr, at level info
	defer root.Close()

	root.ChildLogger("myapp").Info("started", map[string]any{"version": "1.2.0"})
}

func ExampleNewCaptureLogger() {
	// The test creates the logger, and gives it to the code under test.
	log, err := loggerx.NewCaptureLogger(loggerx.NewLoggerConfig(), 0)
	if err != nil {
		fmt.Println(err)
		return
	}
	greeter := log.ChildLogger("greeter")
	greeter.Warning("empty name")

	capture := log.StopCapture()
	line := string(capture.Output)
	fmt.Println(strings.Contains(line, " lvl=warning "), strings.Contains(line, " comp=greeter "))
	// Output:
	// true true
}

func ExampleNewLoggerConfig() {
	cfg := loggerx.NewLoggerConfig()
	cfg.UseJSON = true
	root := newExampleLogger(cfg)

	root.ChildLogger("myapp").Info("started", map[string]any{"version": "1.2.0", "workers": 4})

	printWithoutTS(root.StopCapture().Output)
	// Output:
	// {"comp":"myapp","lvl":"info","msg":"started","version":"1.2.0","workers":4}
}

func ExampleNewLoggerConfigFromMap() {
	// The configuration file of the application, parsed with its parser.
	const file = `{
		"logger_config": {"log_level": "debug", "log_file_max_size": "1.5MB"}
	}`
	var doc map[string]any
	if err := json.Unmarshal([]byte(file), &doc); err != nil {
		fmt.Println(err)
		return
	}
	section, _ := doc["logger_config"].(map[string]any)
	cfg, err := loggerx.NewLoggerConfigFromMap(section)
	if err != nil {
		fmt.Println(err)
		return
	}
	fmt.Println(loggerx.LogLevelName[cfg.LogLevel], cfg.LogFile, cfg.LogFileMaxSize, cfg.LogFileMaxBackupNum)

	_, err = loggerx.NewLoggerConfigFromMap(map[string]any{"log_level": "verbose", "log_path": "x"})
	fmt.Println(err)
	// Output:
	// debug stderr 1572864 1
	// LOGGER_ERROR_CODE_INVALID_CONFIG: log_level: unknown level "verbose"; unknown key log_path
}
