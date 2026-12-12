package logger

import (
	"encoding/json"
	"fmt"
	"math"
	"reflect"
	"sort"
	"strconv"
	"strings"
)

// LoggerConfig is the configuration of the log; see LoggerConfig in
// specs/user-api.md. Its zero value is not the defaults: use
// NewLoggerConfig.
type LoggerConfig struct {
	// UseJSON selects logrus's JSONFormatter rather than its TextFormatter.
	UseJSON bool
	// LogLevel is the least severe level written.
	LogLevel LogLevel
	// DisableSrcFile leaves out the src field.
	DisableSrcFile bool
	// LogFile is "stderr", "" for stderr too, or the path of the log file.
	LogFile string
	// LogFileMaxSize is the size, in bytes, at which the log file is
	// rotated, rounded up to whole megabytes for lumberjack; 0 disables the
	// rotation.
	LogFileMaxSize int
	// LogFileMaxBackupNum is the number of older log files kept, lumberjack's
	// MaxBackups, taken into [minBackupNum, maxBackupNum].
	LogFileMaxBackupNum int
}

// The bounds of LoggerConfig.LogFileMaxBackupNum; see Log File in
// specs/user-api.md.
const (
	minBackupNum = 1
	maxBackupNum = 200000
)

// The configuration keys; see LoggerConfig in specs/user-api.md.
const (
	keyUseJSON             = "use_json"
	keyLogLevel            = "log_level"
	keyDisableSrcFile      = "disable_src_file"
	keyLogFile             = "log_file"
	keyLogFileMaxSize      = "log_file_max_size"
	keyLogFileMaxBackupNum = "log_file_max_backup_num"
)

// stderrLogFile is the value of LoggerConfig.LogFile that stands for stderr,
// as the empty string does.
const stderrLogFile = "stderr"

// NewLoggerConfig returns a configuration with all the defaults; see
// LoggerConfig in specs/user-api.md.
func NewLoggerConfig() LoggerConfig {
	return LoggerConfig{
		UseJSON:             false,
		LogLevel:            LogLevelInfo,
		DisableSrcFile:      false,
		LogFile:             stderrLogFile,
		LogFileMaxSize:      10 * megabyte,
		LogFileMaxBackupNum: 1,
	}
}

// NewLoggerConfigFromMap returns the configuration that m, a parsed section
// of a configuration file, describes, starting from the defaults. The
// problems of every key are reported together, in ascending order of the
// keys; see NewLoggerConfigFromMap in specs/user-api.md.
func NewLoggerConfigFromMap(m map[string]any) (LoggerConfig, *LoggerError) {
	cfg := NewLoggerConfig()
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Strings(keys)

	var problems []string
	for _, k := range keys {
		v := m[k]
		if v == nil {
			continue
		}
		var problem string
		switch k {
		case keyUseJSON:
			problem = convertBool(v, &cfg.UseJSON)
		case keyDisableSrcFile:
			problem = convertBool(v, &cfg.DisableSrcFile)
		case keyLogLevel:
			problem = convertLevel(v, &cfg.LogLevel)
		case keyLogFile:
			problem = convertString(v, &cfg.LogFile)
		case keyLogFileMaxSize:
			problem = convertSize(v, &cfg.LogFileMaxSize)
		case keyLogFileMaxBackupNum:
			problem = convertBackupNum(v, &cfg.LogFileMaxBackupNum)
		default:
			problems = append(problems, "unknown key "+k)
			continue
		}
		if problem != "" {
			problems = append(problems, k+": "+problem)
		}
	}
	if len(problems) > 0 {
		return LoggerConfig{}, newError(LoggerErrorCodeInvalidConfig, "%s", strings.Join(problems, "; "))
	}
	return cfg, nil
}

// ----------------------------------------------------------------------------
// Conversions, each of which sets its result and returns "", or returns the
// problem; see Conversions in specs/user-api.md. A value of a named type is
// converted as a value of its underlying type, e.g. a type Size int as an
// int.

func convertBool(v any, dst *bool) string {
	rv := reflect.ValueOf(v)
	if rv.Kind() != reflect.Bool {
		return wantGot("a bool", v)
	}
	*dst = rv.Bool()
	return ""
}

// asString returns v as a string if it is one: a json.Number is a number,
// not a string.
func asString(v any) (string, bool) {
	if _, ok := v.(json.Number); ok {
		return "", false
	}
	rv := reflect.ValueOf(v)
	if rv.Kind() != reflect.String {
		return "", false
	}
	return rv.String(), true
}

func convertLevel(v any, dst *LogLevel) string {
	s, ok := asString(v)
	if !ok {
		return wantGot("a string", v)
	}
	for l, name := range LogLevelName {
		if strings.EqualFold(s, name) {
			*dst = LogLevel(l)
			return ""
		}
	}
	return fmt.Sprintf("unknown level %q", s)
}

func convertString(v any, dst *string) string {
	s, ok := asString(v)
	if !ok {
		return wantGot("a string", v)
	}
	*dst = s
	return ""
}

func convertBackupNum(v any, dst *int) string {
	n, ok := integer(v)
	if !ok {
		return wantGot("an integer", v)
	}
	*dst = clampBackupNum(n)
	return ""
}

func convertSize(v any, dst *int) string {
	if s, ok := asString(v); ok {
		n, ok := parseSize(s)
		if !ok {
			return fmt.Sprintf("invalid size %q", s)
		}
		*dst = n
		return ""
	}
	n, ok := integer(v)
	if !ok {
		return wantGot("an integer or a size", v)
	}
	*dst = n
	return ""
}

func wantGot(want string, v any) string {
	return fmt.Sprintf("want %s, got %#v", want, v)
}

// integer returns v as an int if v is an integer: a value of an integer
// type, or a floating-point number with an integral value, as JSON parsers
// give every number, or a json.Number of either, as json.Decoder.UseNumber
// gives it; a bool is not an integer. A value beyond the range of int is
// taken as its bound: it is out of the range of every field anyway, and the
// field reports or clamps it.
func integer(v any) (int, bool) {
	if n, ok := v.(json.Number); ok {
		if i, err := n.Int64(); err == nil {
			return int(max(min(i, math.MaxInt), math.MinInt)), true
		}
		f, err := n.Float64()
		if err != nil {
			return 0, false
		}
		return floatInteger(f)
	}
	rv := reflect.ValueOf(v)
	switch rv.Kind() {
	case reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64:
		return int(max(min(rv.Int(), math.MaxInt), math.MinInt)), true
	case reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64, reflect.Uintptr:
		return int(min(rv.Uint(), math.MaxInt)), true
	case reflect.Float32, reflect.Float64:
		return floatInteger(rv.Float())
	}
	return 0, false
}

func floatInteger(f float64) (int, bool) {
	if math.IsNaN(f) || math.IsInf(f, 0) || f != math.Trunc(f) {
		return 0, false
	}
	switch {
	case f >= math.MaxInt:
		return math.MaxInt, true
	case f <= math.MinInt:
		return math.MinInt, true
	}
	return int(f), true
}

// clampBackupNum takes n into the range of LoggerConfig.LogFileMaxBackupNum.
func clampBackupNum(n int) int {
	return max(min(n, maxBackupNum), minBackupNum)
}

// ----------------------------------------------------------------------------
// Size format; see Size Format in specs/user-api.md.

const megabyte = 1 << 20

// sizeUnits holds the units of the size format, the longest first, so that
// "KB" is not read as "B".
var sizeUnits = [...]struct {
	suffix string
	bytes  float64
}{
	{"gb", 1 << 30},
	{"mb", 1 << 20},
	{"kb", 1 << 10},
	{"b", 1},
}

// parseSize returns the bytes of s, in size format, rounded down, and taken
// as math.MaxInt beyond the range of int.
func parseSize(s string) (int, bool) {
	num, unit := strings.ToLower(s), 1.0
	for _, u := range sizeUnits {
		if strings.HasSuffix(num, u.suffix) {
			num, unit = strings.TrimSuffix(num, u.suffix), u.bytes
			break
		}
	}
	digits, dots := 0, 0
	for _, c := range num {
		switch {
		case c >= '0' && c <= '9':
			digits++
		case c == '.':
			dots++
		default:
			return 0, false
		}
	}
	if digits == 0 || dots > 1 {
		return 0, false
	}
	f, err := strconv.ParseFloat(num, 64)
	if err != nil {
		return 0, false
	}
	bytes := math.Floor(f * unit)
	if bytes >= math.MaxInt {
		return math.MaxInt, true
	}
	return int(bytes), true
}
