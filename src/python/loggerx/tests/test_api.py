"""Checks that the exportable names of loggerx are exactly those of the User
API, specs/user-api.md, translated as its Language Mapping says."""

import dataclasses
import inspect
import unittest

import loggerx

LEVELS = ["PANIC", "FATAL", "ERROR", "WARNING", "INFO", "DEBUG", "TRACE"]
ERROR_CODES = ["INVALID_CONFIG", "CLOSE_FAILED", "CAPTURE_ACTIVE", "INVALID_ARGUMENT"]

WANT_NAMES = {
    "Logger",
    "LoggerCapture",
    "LoggerConfig",
    "LoggerError",
    "LoggerErrorCode",
    "LogLevel",
    "log_level_name",
    "new_capture_logger",
    "new_default_root_logger",
    "new_logger_config",
    "new_logger_config_from_map",
    "new_root_logger",
    *(f"LOG_LEVEL_{name}" for name in LEVELS),
    *(f"LOGGER_ERROR_CODE_{name}" for name in ERROR_CODES),
}


class APITest(unittest.TestCase):
    def test_names(self) -> None:
        self.assertEqual(set(loggerx.__all__), WANT_NAMES)
        public = {n for n in dir(loggerx) if not n.startswith("_")}
        self.assertEqual(public, WANT_NAMES)

    def test_logger_methods(self) -> None:
        self.assertTrue(inspect.isabstract(loggerx.Logger))
        self.assertEqual(
            set(loggerx.Logger.__abstractmethods__),
            {
                "trace",
                "debug",
                "info",
                "warning",
                "error",
                "fatal",
                "panic",
                "child_logger",
                "set_level",
                "close",
                "start_capture",
                "stop_capture",
            },
        )
        params = inspect.signature(loggerx.Logger.info).parameters
        self.assertEqual(params["extra"].default, None)

    def test_structures(self) -> None:
        fields = [f.name for f in dataclasses.fields(loggerx.LoggerConfig)]
        self.assertEqual(
            fields,
            [
                "UseJSON",
                "LogLevel",
                "DisableSrcFile",
                "LogFile",
                "LogFileMaxSize",
                "LogFileMaxBackupNum",
            ],
        )
        self.assertEqual(loggerx.new_logger_config(), loggerx.LoggerConfig())
        fields = [f.name for f in dataclasses.fields(loggerx.LoggerCapture)]
        self.assertEqual(fields, ["Output", "Dropped"])

    def test_enumerations(self) -> None:
        for value, name in enumerate(LEVELS):
            level = getattr(loggerx, f"LOG_LEVEL_{name}")
            self.assertIsInstance(level, loggerx.LogLevel)
            self.assertEqual(level, value)
            self.assertEqual(loggerx.log_level_name[level], name.lower())
        self.assertIsInstance(loggerx.log_level_name, tuple)
        self.assertEqual(len(loggerx.log_level_name), 7)
        for name in ERROR_CODES:
            code = getattr(loggerx, f"LOGGER_ERROR_CODE_{name}")
            self.assertIsInstance(code, loggerx.LoggerErrorCode)

    def test_error(self) -> None:
        err = loggerx.LoggerError(loggerx.LOGGER_ERROR_CODE_CLOSE_FAILED, "disk full")
        self.assertIsInstance(err, Exception)
        self.assertIs(err.Code, loggerx.LOGGER_ERROR_CODE_CLOSE_FAILED)
        self.assertEqual(err.Text, "disk full")
        self.assertEqual(str(err), "LOGGER_ERROR_CODE_CLOSE_FAILED: disk full")
        with self.assertRaises(AttributeError):
            err.Code = loggerx.LOGGER_ERROR_CODE_INVALID_CONFIG  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
