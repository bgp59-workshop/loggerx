"""Creates a root logger from a configuration section; see config-map in
specs/examples.md."""

import json
import sys

import loggerx

CONFIG = """{"logger_config": {"log_level": "debug", "use_json": true,
                               "log_file_max_size": "10MB"}}"""


def main() -> None:
    doc = json.loads(CONFIG)
    cfg = loggerx.new_logger_config_from_map(doc["logger_config"])
    root = loggerx.new_root_logger(cfg)
    root.child_logger("myapp").debug("configured", {"max_size": cfg.LogFileMaxSize})

    try:
        loggerx.new_logger_config_from_map({"log_level": "verbose", "log_path": "x"})
    except loggerx.LoggerError as err:
        print(err)  # unknown level "verbose"; unknown key log_path
    else:
        print("want an error, got none", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except loggerx.LoggerError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
