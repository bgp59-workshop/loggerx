"""The Quick Start of specs/user-api.md, writing to stderr; see quick-start
in specs/examples.md."""

import sys
from datetime import timedelta

import loggerx


def main() -> None:
    try:
        root = loggerx.new_root_logger(
            loggerx.new_logger_config()
        )  # plain text to stderr
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
    log = root.child_logger("myapp")
    log.info("started", {"version": "1.2.0"})
    db = log.child_logger("+db")
    db.warning("slow query", {"table": "items", "duration": timedelta(seconds=1.5)})
    try:
        root.close()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
