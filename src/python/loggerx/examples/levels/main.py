"""Calls every level method, and catches what Panic raises; see levels in
specs/examples.md."""

import sys

import loggerx


def main() -> None:
    cfg = loggerx.new_logger_config()
    cfg.LogLevel = loggerx.LOG_LEVEL_TRACE
    root = loggerx.new_root_logger(cfg)
    log = root.child_logger("levels")
    log.trace("trace")
    log.debug("debug")
    log.info("info")
    log.warning("warning")
    log.error("error", {"err": Exception("boom")})
    try:
        log.panic("panic")
    except RuntimeError as recovered:
        print(f"recovered: {recovered}")
    # Not fatal: it would exit with status 1.


if __name__ == "__main__":
    try:
        main()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
