package logger

import (
	"encoding/json"
	"math"
)

// Named types, whose values are converted as those of their underlying
// type.
type (
	namedInt    int
	namedUint8  uint8
	namedString string
	namedBool   bool
)

// withConfig returns the defaults, changed by set.
func withConfig(set func(*LoggerConfig)) LoggerConfig {
	cfg := NewLoggerConfig()
	set(&cfg)
	return cfg
}

var configFromMapTestCases = []configFromMapTestCase{
	{
		name: "nilMap",
		desc: "a nil map, e.g. a missing section, gives the defaults",
		m:    nil,
		want: NewLoggerConfig(),
	},
	{
		name: "nilValues",
		desc: "a nil value, e.g. left empty in YAML, keeps the default",
		m:    map[string]any{"use_json": nil, "log_level": nil, "log_file_max_size": nil},
		want: NewLoggerConfig(),
	},
	{
		name: "allKeys",
		desc: "every key, as a YAML parser gives them",
		m: map[string]any{
			"use_json": true, "log_level": "DEBUG", "disable_src_file": true,
			"log_file": "/tmp/app.log", "log_file_max_size": "1.5KB", "log_file_max_backup_num": 3,
		},
		want: LoggerConfig{
			UseJSON: true, LogLevel: LogLevelDebug, DisableSrcFile: true,
			LogFile: "/tmp/app.log", LogFileMaxSize: 1536, LogFileMaxBackupNum: 3,
		},
	},
	{
		name: "jsonNumbers",
		desc: "integers as float64, as JSON parsers give them",
		m:    map[string]any{"log_file_max_size": 2048.0, "log_file_max_backup_num": 5.0},
		want: withConfig(func(c *LoggerConfig) { c.LogFileMaxSize, c.LogFileMaxBackupNum = 2048, 5 }),
	},
	{
		name: "negativeSizeKept",
		desc: "a negative size is converted: NewRootLogger reports it",
		m:    map[string]any{"log_file_max_size": -1},
		want: withConfig(func(c *LoggerConfig) { c.LogFileMaxSize = -1 }),
	},
	{
		name: "backupNumClampedLow",
		desc: "a backup number below 1 is taken as 1",
		m:    map[string]any{"log_file_max_backup_num": 0},
		want: withConfig(func(c *LoggerConfig) { c.LogFileMaxBackupNum = 1 }),
	},
	{
		name: "backupNumClampedHigh",
		desc: "a backup number above 200000 is taken as 200000",
		m:    map[string]any{"log_file_max_backup_num": uint64(math.MaxUint64)},
		want: withConfig(func(c *LoggerConfig) { c.LogFileMaxBackupNum = 200000 }),
	},
	{
		name: "namedTypes",
		desc: "values of named types, converted as their underlying type",
		m: map[string]any{
			"use_json": namedBool(true), "log_level": namedString("debug"), "log_file": namedString("/tmp/a.log"),
			"log_file_max_size": namedInt(2048), "log_file_max_backup_num": namedUint8(3),
		},
		want: withConfig(func(c *LoggerConfig) {
			c.UseJSON, c.LogLevel, c.LogFile, c.LogFileMaxSize, c.LogFileMaxBackupNum = true, LogLevelDebug, "/tmp/a.log", 2048, 3
		}),
	},
	{
		name: "namedSizeString",
		desc: "a size in size format, of a named string type",
		m:    map[string]any{"log_file_max_size": namedString("1KB")},
		want: withConfig(func(c *LoggerConfig) { c.LogFileMaxSize = 1024 }),
	},
	{
		name: "jsonNumber",
		desc: "json.Number values, as json.Decoder.UseNumber gives them",
		m:    map[string]any{"log_file_max_size": json.Number("1024"), "log_file_max_backup_num": json.Number("5.0")},
		want: withConfig(func(c *LoggerConfig) { c.LogFileMaxSize, c.LogFileMaxBackupNum = 1024, 5 }),
	},
	{
		name:    "jsonNumberFraction",
		desc:    "a json.Number is a number, not a size string: a fraction is not an integer",
		m:       map[string]any{"log_file_max_size": json.Number("1.5"), "log_level": json.Number("4")},
		wantErr: `log_file_max_size: want an integer or a size, got "1.5"; log_level: want a string, got "4"`,
	},
	{
		name:    "unknownLevelAndKey",
		desc:    "the example of the spec: every problem, sorted by key",
		m:       map[string]any{"log_path": "x", "log_level": "verbose"},
		wantErr: `log_level: unknown level "verbose"; unknown key log_path`,
	},
	{
		name:    "keyCase",
		desc:    "the keys are matched with their case",
		m:       map[string]any{"Use_JSON": true},
		wantErr: "unknown key Use_JSON",
	},
	{
		name: "wrongTypes",
		desc: "a value of the wrong type, for every key",
		m: map[string]any{
			"use_json": "yes", "disable_src_file": 1, "log_level": 4, "log_file": 3,
			"log_file_max_size": true, "log_file_max_backup_num": 1.5,
		},
		wantErr: `disable_src_file: want a bool, got 1; log_file: want a string, got 3; ` +
			`log_file_max_backup_num: want an integer, got 1.5; ` +
			`log_file_max_size: want an integer or a size, got true; log_level: want a string, got 4; ` +
			`use_json: want a bool, got "yes"`,
	},
	{
		name:    "invalidSize",
		desc:    "a string that is not in size format",
		m:       map[string]any{"log_file_max_size": "10 MB"},
		wantErr: `log_file_max_size: invalid size "10 MB"`,
	},
}

var parseSizeTestCases = []parseSizeTestCase{
	{"512", 512, true},
	{"512B", 512, true},
	{"10MB", 10485760, true},
	{"10mb", 10485760, true},
	{"1.5KB", 1536, true},
	{".5kB", 512, true},
	{"10.", 10, true},
	{"1GB", 1073741824, true},
	{"0.1KB", 102, true},
	{"0", 0, true},
	{"99999999999999GB", math.MaxInt, true},
	{"", 0, false},
	{"MB", 0, false},
	{".", 0, false},
	{"10 MB", 0, false},
	{"-1", 0, false},
	{"+1", 0, false},
	{"1e3", 0, false},
	{"1.2.3", 0, false},
	{"10TB", 0, false},
	{"10BB", 0, false},
}
