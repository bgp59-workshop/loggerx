package logger

import (
	"encoding/json"
	"fmt"
	"reflect"
)

// textValue returns the value that logrus's TextFormatter writes for v, an
// extra value, as Values in specs/user-api.md says: the TextFormatter
// already writes fmt.Sprint(v), the text form of Extra in
// specs/user-api.md, so that only nil, which fmt.Sprint writes "<nil>", is
// changed.
func textValue(v any) any {
	if isNil(v) {
		return "null"
	}
	return v
}

// jsonValue returns the value that logrus's JSONFormatter writes for v, an
// extra value, as Values in specs/user-api.md says: nil as null, an error,
// or any other value with a String method, as its text, and a value that
// encoding/json cannot encode, e.g. a func or a NaN, as fmt.Sprint(v) rather
// than losing the entry, as the JSONFormatter would.
func jsonValue(v any) any {
	switch v.(type) {
	case string, bool, int, int8, int16, int32, int64,
		uint, uint8, uint16, uint32, uint64:
		return v
	}
	if isNil(v) {
		return nil
	}
	switch t := v.(type) {
	case error:
		return t.Error()
	case fmt.Stringer:
		return t.String()
	}
	if _, err := json.Marshal(v); err != nil {
		return fmt.Sprint(v)
	}
	return v
}

// isNil tells whether v is nil, or a nil value of a type that has one: a
// nil pointer, e.g. a nil *LoggerError, whose Error method would fail, or a
// nil map, slice, func or chan, which fmt.Sprint writes "map[]", "[]" or
// "<nil>".
func isNil(v any) bool {
	if v == nil {
		return true
	}
	rv := reflect.ValueOf(v)
	switch rv.Kind() {
	case reflect.Pointer, reflect.Map, reflect.Slice, reflect.Func, reflect.Chan, reflect.Interface:
		return rv.IsNil()
	}
	return false
}
