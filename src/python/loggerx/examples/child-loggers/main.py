"""A library that takes its logger from its user; see child-loggers in
specs/examples.md."""

import sys

import loggerx


class Client:
    """Stands for a library that logs through the logger its user gives
    it, if any."""

    def __init__(self, logger: loggerx.Logger | None) -> None:
        self._log = logger.child_logger("+client") if logger is not None else None

    def get(self, url: str) -> None:
        if self._log is not None:
            self._log.info("get", {"url": url})


def main() -> None:
    root = loggerx.new_root_logger(loggerx.new_logger_config())
    Client(root.child_logger("somelib")).get("http://a")  # comp=somelib.client
    Client(root.child_logger("other")).get("http://b")  # comp=other.client
    Client(None).get("http://c")  # no entry


if __name__ == "__main__":
    try:
        main()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
