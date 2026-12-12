// Command config-map creates a root logger from a configuration section;
// see config-map in specs/examples.md.
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/bgp59/loggerx/src/go/loggerx"
)

const config = `{"logger_config": {"log_level": "debug", "use_json": true,
                                   "log_file_max_size": "10MB"}}`

func main() {
	var doc map[string]any
	if err := json.Unmarshal([]byte(config), &doc); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	section, _ := doc["logger_config"].(map[string]any)
	cfg, err := loggerx.NewLoggerConfigFromMap(section)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	root, err := loggerx.NewRootLogger(cfg)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	root.ChildLogger("myapp").Debug("configured", map[string]any{"max_size": cfg.LogFileMaxSize})

	_, err = loggerx.NewLoggerConfigFromMap(map[string]any{"log_level": "verbose", "log_path": "x"})
	if err == nil {
		fmt.Fprintln(os.Stderr, "want an error, got none")
		os.Exit(1)
	}
	fmt.Println(err.Error()) // unknown level "verbose"; unknown key log_path
}
