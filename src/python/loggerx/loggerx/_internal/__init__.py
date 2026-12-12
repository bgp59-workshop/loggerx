"""The implementation of loggerx, on top of the standard `logging` package.

It defines the exportable names, which `loggerx/__init__.py` imports; every
other name is internal. See the User API, specs/user-api.md.
"""

from .capture import LoggerCapture
from .config import LoggerConfig, new_logger_config, new_logger_config_from_map
from .errors import (
    LOGGER_ERROR_CODE_CAPTURE_ACTIVE,
    LOGGER_ERROR_CODE_CLOSE_FAILED,
    LOGGER_ERROR_CODE_INVALID_ARGUMENT,
    LOGGER_ERROR_CODE_INVALID_CONFIG,
    LoggerError,
    LoggerErrorCode,
)
from .levels import (
    LOG_LEVEL_DEBUG,
    LOG_LEVEL_ERROR,
    LOG_LEVEL_FATAL,
    LOG_LEVEL_INFO,
    LOG_LEVEL_PANIC,
    LOG_LEVEL_TRACE,
    LOG_LEVEL_WARNING,
    LogLevel,
    log_level_name,
)
from .logger import (
    Logger,
    new_capture_logger,
    new_default_root_logger,
    new_root_logger,
)

__all__ = [
    "LOGGER_ERROR_CODE_CAPTURE_ACTIVE",
    "LOGGER_ERROR_CODE_CLOSE_FAILED",
    "LOGGER_ERROR_CODE_INVALID_ARGUMENT",
    "LOGGER_ERROR_CODE_INVALID_CONFIG",
    "LOG_LEVEL_DEBUG",
    "LOG_LEVEL_ERROR",
    "LOG_LEVEL_FATAL",
    "LOG_LEVEL_INFO",
    "LOG_LEVEL_PANIC",
    "LOG_LEVEL_TRACE",
    "LOG_LEVEL_WARNING",
    "LogLevel",
    "Logger",
    "LoggerCapture",
    "LoggerConfig",
    "LoggerError",
    "LoggerErrorCode",
    "log_level_name",
    "new_capture_logger",
    "new_default_root_logger",
    "new_logger_config",
    "new_logger_config_from_map",
    "new_root_logger",
]
