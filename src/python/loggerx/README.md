# loggerx for Python

The Python implementation of the
[User API](https://github.com/bgp59/loggerx/blob/main/specs/user-api.md),
on the standard `logging` package, with no other dependency. It needs
Python 3.12 or later.

```python
import loggerx

root = loggerx.new_default_root_logger()  # plain text to stderr, at level info
log = root.child_logger("myapp")
log.info("started", {"version": "1.2.0"})
db = log.child_logger("+db")  # comp=myapp.db
db.info("connected", {"host": "db-1", "port": 5432})
root.close()
```

`new_root_logger` takes a configuration instead, e.g. for a log file, and
raises `LoggerError` if it is invalid.

The [Python API](../../../docs/PythonAPI.md) documents every name. The
names follow the User API's
[Language Mapping](https://github.com/bgp59/loggerx/blob/main/specs/user-api.md#language-mapping):
the functions and methods are in snake case, e.g. `child_logger`, and
raise `LoggerError` in place of returning `err`.

The [examples](examples/) show each use case, as
[Examples](https://github.com/bgp59/loggerx/blob/main/specs/examples.md)
describes them.

## Development

### Python Environment

Create a virtual environment per Python version at the project root, named
`.python-VER`, e.g. `.python-3.12`, and a symlink, `.python`, to the one to
use. The symlink determines which version of Python runs the tests and the
other development tools. From the project root:

```bash
conda create -p .python-3.12 python=3.12  # or: python3.12 -m venv .python-3.12
ln -sfn .python-3.12 .python
```

To test with another version, create its environment, point `.python` to it,
then install the development tools in it, as below. Git ignores both the
environments and the symlink.

### Build And Test

From this directory, with the project's `.python/bin` first in the `PATH`,
install the package in editable mode with its development tools, then:

```bash
export PATH="$(cd ../../.. && pwd)/.python/bin:$PATH"
pip install -e ".[dev]"                   # once per environment
python -m unittest                        # the tests, and every example
python tools/gen_api_md.py                # regenerate docs/PythonAPI.md
ruff format . && ruff check .
mypy loggerx tests tools
python -m build --wheel --outdir ../../../release .
```

### Documentation

[docs/PythonAPI.md](../../../docs/PythonAPI.md) is generated from the
docstrings of the exportable names, those of `loggerx.__all__`, and from
the package docstring in `loggerx/__init__.py`. Don't edit it by hand:
change the docstrings, then regenerate it, from this directory:

```bash
python tools/gen_api_md.py
```

Regenerate it after any change to those docstrings, and after any change
above one of those names in its source file: the doc links each name to
its source line. `python -m unittest` fails while the doc is out of date:
`tests/test_api_doc.py` runs `python tools/gen_api_md.py --check`.
`tools/gen_api_md.py` uses only the standard library, so the `dev` extra
isn't needed to run it.
