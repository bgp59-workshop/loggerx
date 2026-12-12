package logger

import "fmt"

// LoggerErrorCode tells the errors of the package apart; see Errors in
// specs/user-api.md.
type LoggerErrorCode int32

// The error codes; see Errors in specs/user-api.md.
const (
	LoggerErrorCodeInvalidConfig LoggerErrorCode = iota
	LoggerErrorCodeCloseFailed
	LoggerErrorCodeCaptureActive
	LoggerErrorCodeInvalidArgument
)

// errorCodeName holds the names of the codes, as Errors in
// specs/user-api.md writes them, indexed by LoggerErrorCode.
var errorCodeName = [...]string{
	LoggerErrorCodeInvalidConfig:   "LOGGER_ERROR_CODE_INVALID_CONFIG",
	LoggerErrorCodeCloseFailed:     "LOGGER_ERROR_CODE_CLOSE_FAILED",
	LoggerErrorCodeCaptureActive:   "LOGGER_ERROR_CODE_CAPTURE_ACTIVE",
	LoggerErrorCodeInvalidArgument: "LOGGER_ERROR_CODE_INVALID_ARGUMENT",
}

// LoggerError is an error of the package, returned as a *LoggerError, nil
// on success, never as the error interface, so that a nil result is a true
// nil; see Errors and Results and Errors in specs/user-api.md.
type LoggerError struct {
	// Code is the error code.
	Code LoggerErrorCode
	// Text describes the problem.
	Text string
}

// Error returns "<Code>: <Text>", with <Code> the name of the code as
// specs/user-api.md writes it.
func (e *LoggerError) Error() string {
	name := fmt.Sprintf("LOGGER_ERROR_CODE(%d)", e.Code)
	if e.Code >= 0 && int(e.Code) < len(errorCodeName) {
		name = errorCodeName[e.Code]
	}
	return name + ": " + e.Text
}

// newError returns a *LoggerError of code, with the text that format and
// args give.
func newError(code LoggerErrorCode, format string, args ...any) *LoggerError {
	return &LoggerError{Code: code, Text: fmt.Sprintf(format, args...)}
}
