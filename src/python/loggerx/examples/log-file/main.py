"""Writes a rotated log file; see log-file in specs/examples.md."""

import os
import sys
import tempfile

import loggerx


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="loggerx-log-file-") as dir:
        cfg = loggerx.new_logger_config()
        cfg.LogFile = os.path.join(dir, "app.log")
        cfg.LogFileMaxSize = 1048576  # 1MB, Go's smallest size
        cfg.LogFileMaxBackupNum = 2
        root = loggerx.new_root_logger(cfg)
        log = root.child_logger("myapp")
        pad = "x" * 1000
        for i in range(1, 3001):
            log.info("filler", {"i": i, "pad": pad})
        root.close()

        for name in sorted(os.listdir(dir)):
            print(name, os.path.getsize(os.path.join(dir, name)))


if __name__ == "__main__":
    try:
        main()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
