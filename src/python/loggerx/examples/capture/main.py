"""Code that logs, Greeter, which test_capture.py tests with the Testing
Support of specs/user-api.md; see capture in specs/examples.md."""

import sys

import loggerx


class Greeter:
    """The code under test."""

    def __init__(self, logger: loggerx.Logger) -> None:
        self._log = logger

    def greet(self, name: str) -> None:
        """Logs a greeting of name, or a warning if name is empty."""
        if not name:
            self._log.warning("empty name")
        else:
            self._log.info("hello", {"name": name})


def main() -> None:
    root = loggerx.new_root_logger(loggerx.new_logger_config())
    greeter = Greeter(root.child_logger("greeter"))
    greeter.greet("world")
    greeter.greet("")


if __name__ == "__main__":
    try:
        main()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
