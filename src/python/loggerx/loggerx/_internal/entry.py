"""The formatters of the entries, key=value plain text and JSON.

They are `logging.Formatter`s of the `logging.LogRecord` that a tree's
logger writes for each entry: its `name` is the component, its `pathname`
and `lineno` the source of the call, its `msg` the message, and its
`EXTRA_ATTR` attribute the `extra` map. See Log Entries in
specs/user-api.md.
"""

import json
import logging
import math
from datetime import datetime, tzinfo
from typing import Any

from .levels import LIB_LEVEL_NAME

EXTRA_ATTR = "loggerx_extra"
"""The attribute of a `LogRecord` that holds the `extra` map, or None."""

# The keys of the fields that an extra key never replaces; see Fields in
# specs/user-api.md.
_RESERVED = frozenset(("ts", "lvl", "comp", "src", "msg"))

# The prefix of an extra key equal to a reserved key; see Formats in
# specs/user-api.md.
_CLASH_PREFIX = "extra."


def _extra_key(key: str, extra: dict[str, Any]) -> str:
    """Returns the key written for the extra key `key`, of the map `extra`.

    That is `key`, or, if it is reserved, `key` prefixed with
    `_CLASH_PREFIX` as many times as needed for a key that `extra` does
    not hold, so that no value replaces another.
    """
    if key not in _RESERVED:
        return key
    while True:
        key = _CLASH_PREFIX + key
        if key not in extra:
            return key


class _EntryFormatter(logging.Formatter):
    """The fields of an entry, which its subclasses write in a format."""

    def __init__(self, disable_src: bool, tz: tzinfo | None = None) -> None:
        """`tz` is the time zone of `ts`, None for the local one."""
        super().__init__()
        self._disable_src = disable_src
        self._tz = tz

    def _fields(self, record: logging.LogRecord) -> list[tuple[str, Any]]:
        """Returns the fields of `record`, in the order of Fields in
        specs/user-api.md, then the extra fields, sorted by key, with the
        values of `extra` as given."""
        ts = datetime.fromtimestamp(record.created).astimezone(self._tz)
        fields: list[tuple[str, Any]] = [
            ("ts", ts.isoformat(timespec="milliseconds")),
            ("lvl", LIB_LEVEL_NAME[record.levelno]),
        ]
        if record.name:
            fields.append(("comp", record.name))
        if not self._disable_src:
            fields.append(("src", f"{record.filename}:{record.lineno}"))
        fields.append(("msg", str(record.msg)))
        extra = getattr(record, EXTRA_ATTR, None)
        if extra:
            renamed = ((_extra_key(k, extra), v) for k, v in extra.items())
            # str: a key of another type must not lose the entry.
            fields.extend(sorted(renamed, key=lambda kv: str(kv[0])))
        return fields


# ----------------------------------------------------------------------------
# Plain text


def _text(value: Any) -> str:
    """Returns the text form of `value`, `str(value)`, or, if that raises,
    the default repr, which never does, so that the entry is not lost."""
    try:
        return str(value)
    except Exception:
        return object.__repr__(value)


def text_value(value: Any) -> str:
    """Returns the text that the plain text format writes for `value`, an
    extra value, before quoting it; see Values in specs/user-api.md."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        # int(): a subclass of int, e.g. an enum, may have a str of its own.
        return str(int(value))
    return _text(value)


def _needs_quotes(s: str) -> bool:
    """Tells whether `s` is quoted: empty, or with a space, a `"`, a `=` or
    a control character; see Formats in specs/user-api.md."""
    return not s or any(c in ' "=' or c < " " or "\x7f" <= c <= "\x9f" for c in s)


def quote(s: str) -> str:
    """Returns `s` as plain text writes it: as is, or as a JSON string,
    which escapes a newline, so that an entry stays on one line."""
    return json.dumps(s, ensure_ascii=False) if _needs_quotes(s) else s


class TextFormatter(_EntryFormatter):
    """Writes an entry as key=value plain text; see Formats in
    specs/user-api.md."""

    def format(self, record: logging.LogRecord) -> str:
        return " ".join(
            f"{key}={quote(text_value(v))}" for key, v in self._fields(record)
        )


# ----------------------------------------------------------------------------
# JSON


def json_value(value: Any) -> Any:
    """Returns the value that the JSON format writes for `value`, an extra
    value; see Values in specs/user-api.md.

    Strings, numbers, booleans and None are written as such, and lists and
    maps as their JSON encoding, if they have one. Anything else, or a
    value that JSON cannot encode, e.g. a NaN or a list holding an
    exception, is written as its text, so that the entry is not lost.
    """
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (list, tuple, dict)):
        try:
            json.dumps(value, allow_nan=False)
        except (TypeError, ValueError):
            return _text(value)
        return value
    return _text(value)


class JSONFormatter(_EntryFormatter):
    """Writes an entry as a JSON object, with the keys in the order of
    plain text; see Formats in specs/user-api.md."""

    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {key: json_value(v) for key, v in self._fields(record)},
            ensure_ascii=False,
            separators=(",", ":"),
        )
