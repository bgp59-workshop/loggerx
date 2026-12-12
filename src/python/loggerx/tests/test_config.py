"""Tests of the configuration: LoggerConfig and NewLoggerConfigFromMap in
specs/user-api.md."""

import unittest

from loggerx._internal.config import (
    LoggerConfig,
    new_logger_config,
    new_logger_config_from_map,
    parse_size,
)
from loggerx._internal.errors import LOGGER_ERROR_CODE_INVALID_CONFIG, LoggerError
from loggerx._internal.levels import LOG_LEVEL_INFO

from .config_cases import CONFIG_FROM_MAP_CASES, PARSE_SIZE_CASES, ConfigFromMapCase


class NewLoggerConfigTest(unittest.TestCase):
    def test_defaults(self) -> None:
        cfg = new_logger_config()
        self.assertEqual(cfg, LoggerConfig())
        self.assertIs(cfg.UseJSON, False)
        self.assertIs(cfg.LogLevel, LOG_LEVEL_INFO)
        self.assertIs(cfg.DisableSrcFile, False)
        self.assertEqual(cfg.LogFile, "stderr")
        self.assertEqual(cfg.LogFileMaxSize, 10485760)
        self.assertEqual(cfg.LogFileMaxBackupNum, 1)


class NewLoggerConfigFromMapTest(unittest.TestCase):
    def run_case(self, case: ConfigFromMapCase) -> None:
        if case.want_err:
            with self.assertRaises(LoggerError) as cm:
                new_logger_config_from_map(case.m)
            self.assertEqual(cm.exception.Code, LOGGER_ERROR_CODE_INVALID_CONFIG)
            self.assertEqual(cm.exception.Text, case.want_err)
            return
        self.assertEqual(new_logger_config_from_map(case.m), case.want)

    def test_cases(self) -> None:
        for case in CONFIG_FROM_MAP_CASES:
            with self.subTest(case.name, desc=case.desc):
                self.run_case(case)


class ParseSizeTest(unittest.TestCase):
    def test_cases(self) -> None:
        for s, want in PARSE_SIZE_CASES:
            with self.subTest(s=s):
                self.assertEqual(parse_size(s), want)


if __name__ == "__main__":
    unittest.main()
