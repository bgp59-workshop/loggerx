"""Sets the level of a running tree; see set-level in specs/examples.md."""

import sys
from typing import cast

import loggerx


def main() -> None:
    root = loggerx.new_root_logger(loggerx.new_logger_config())
    log = root.child_logger("myapp")
    log.debug("hidden")  # below info: not written
    root.set_level(loggerx.LOG_LEVEL_DEBUG)  # through the root
    log.debug("shown")  # a child created before
    try:
        # Through a child; 7 is not a LogLevel: LogLevel(7) would raise.
        log.set_level(cast(loggerx.LogLevel, 7))
    except loggerx.LoggerError as err:
        print(err)
    else:
        print("want an error, got none", file=sys.stderr)
        sys.exit(1)
    log.debug("still shown")  # the level is unchanged


if __name__ == "__main__":
    try:
        main()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
