package logger

import (
	"encoding/json"
	"math"
	"reflect"
	"testing"
)

type configFromMapTestCase struct {
	name    string
	desc    string
	m       map[string]any
	want    LoggerConfig // compared on success only
	wantErr string       // Text of the error, "" for success
}

func runConfigFromMapTest(t *testing.T, tc configFromMapTestCase) {
	t.Helper()
	got, err := NewLoggerConfigFromMap(tc.m)
	if tc.wantErr != "" {
		if err == nil {
			t.Fatalf("%s: got no error, want %q", tc.desc, tc.wantErr)
		}
		if err.Code != LoggerErrorCodeInvalidConfig || err.Text != tc.wantErr {
			t.Errorf("%s:\n got: %d %q\nwant: %d %q", tc.desc, err.Code, err.Text, LoggerErrorCodeInvalidConfig, tc.wantErr)
		}
		return
	}
	if err != nil {
		t.Fatalf("%s: got error %v, want none", tc.desc, err)
	}
	if !reflect.DeepEqual(got, tc.want) {
		t.Errorf("%s:\n got: %+v\nwant: %+v", tc.desc, got, tc.want)
	}
}

func TestNewLoggerConfigFromMap(t *testing.T) {
	for _, tc := range configFromMapTestCases {
		t.Run(tc.name, func(t *testing.T) { runConfigFromMapTest(t, tc) })
	}
}

func TestNewLoggerConfig(t *testing.T) {
	want := LoggerConfig{LogLevel: LogLevelInfo, LogFile: "stderr", LogFileMaxSize: 10485760, LogFileMaxBackupNum: 1}
	if got := NewLoggerConfig(); got != want {
		t.Errorf("got %+v, want %+v", got, want)
	}
}

type parseSizeTestCase struct {
	in     string
	want   int
	wantOK bool
}

func TestParseSize(t *testing.T) {
	for _, tc := range parseSizeTestCases {
		t.Run(tc.in, func(t *testing.T) {
			got, ok := parseSize(tc.in)
			if got != tc.want || ok != tc.wantOK {
				t.Errorf("parseSize(%q): got %d, %v, want %d, %v", tc.in, got, ok, tc.want, tc.wantOK)
			}
		})
	}
}

type integerTestCase struct {
	name   string
	in     any
	want   int
	wantOK bool
}

func TestInteger(t *testing.T) {
	cases := []integerTestCase{
		{"int", 3, 3, true},
		{"int8", int8(-3), -3, true},
		{"int64", int64(1 << 40), 1 << 40, true},
		{"uint8", uint8(3), 3, true},
		{"uint64Max", uint64(math.MaxUint64), math.MaxInt, true},
		{"float64Integral", 3.0, 3, true},
		{"float32Integral", float32(3), 3, true},
		{"float64Fraction", 3.5, 0, false},
		{"float64Huge", 1e30, math.MaxInt, true},
		{"float64HugeNegative", -1e30, math.MinInt, true},
		{"nan", math.NaN(), 0, false},
		{"inf", math.Inf(1), 0, false},
		{"uintptr", uintptr(7), 7, true},
		{"namedInt", namedInt(-5), -5, true},
		{"jsonNumberInt", json.Number("42"), 42, true},
		{"jsonNumberFloat", json.Number("4e1"), 40, true},
		{"jsonNumberFraction", json.Number("4.5"), 0, false},
		{"jsonNumberHuge", json.Number("99999999999999999999"), math.MaxInt, true},
		{"bool", true, 0, false},
		{"namedBool", namedBool(true), 0, false},
		{"string", "3", 0, false},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			got, ok := integer(tc.in)
			if got != tc.want || ok != tc.wantOK {
				t.Errorf("integer(%#v): got %d, %v, want %d, %v", tc.in, got, ok, tc.want, tc.wantOK)
			}
		})
	}
}
