"""Tests of the formatters: Log Entries in specs/user-api.md."""

import json
import logging
import unittest
from datetime import datetime, timedelta, timezone
from typing import Any

from loggerx._internal.entry import EXTRA_ATTR, JSONFormatter, TextFormatter
from loggerx._internal.levels import LIB_LEVEL, LogLevel

from .entry_cases import ENTRY_CASES, LEVEL_NAMES, EntryCase

# The time zone and the time of the records: 2026-12-05T11:11:12.345+01:00.
TZ = timezone(timedelta(hours=1))
CREATED = datetime(2026, 12, 5, 11, 11, 12, 345000, tzinfo=TZ).timestamp()


def new_record(
    comp: str, level: LogLevel, msg: str, extra: dict[str, Any] | None
) -> logging.LogRecord:
    """Returns the record of an entry, as a tree's logger makes it, called
    from client.py:412."""
    record = logging.LogRecord(
        comp, LIB_LEVEL[level], "/src/app/client.py", 412, msg, None, None
    )
    record.created = CREATED
    setattr(record, EXTRA_ATTR, extra)
    return record


class FormatterTest(unittest.TestCase):
    def run_case(self, case: EntryCase) -> None:
        record = new_record(case.comp, case.level, case.msg, case.extra)
        got_text = TextFormatter(case.disable_src, TZ).format(record)
        self.assertEqual(got_text, case.want_text, "text")
        got_json = JSONFormatter(case.disable_src, TZ).format(record)
        self.assertEqual(got_json, case.want_json, "json")
        # Whatever the values, an entry is one line, and valid JSON.
        self.assertNotIn("\n", got_text)
        json.loads(got_json)

    def test_cases(self) -> None:
        for case in ENTRY_CASES:
            with self.subTest(case.name, desc=case.desc):
                self.run_case(case)

    def test_levels(self) -> None:
        for level, name in LEVEL_NAMES:
            with self.subTest(name):
                record = new_record("", level, "m", None)
                got = TextFormatter(True, TZ).format(record)
                self.assertEqual(
                    got, f"ts=2026-12-05T11:11:12.345+01:00 lvl={name} msg=m"
                )

    def test_str_fails(self) -> None:
        """A value whose str raises is written as its default repr, rather
        than losing the entry."""

        class BadStr:
            def __str__(self) -> str:
                raise RuntimeError("no text")

        record = new_record("", LogLevel(4), "m", {"v": BadStr()})
        want = r"<[\w.<>]+\.BadStr object at 0x[0-9a-f]+>"
        text = TextFormatter(True, TZ).format(record)
        self.assertRegex(text, f' msg=m v="{want}"$')
        got = json.loads(JSONFormatter(True, TZ).format(record))
        self.assertRegex(got["v"], f"^{want}$")

    def test_local_time(self) -> None:
        """Without a time zone, ts is in the local one, with its offset."""
        record = new_record("", LogLevel(4), "m", None)
        ts = json.loads(JSONFormatter(True).format(record))["ts"]
        want = datetime.fromtimestamp(CREATED).astimezone()
        self.assertEqual(datetime.fromisoformat(ts), want)
        self.assertRegex(ts, r"\.345[+-]\d\d:\d\d$")


if __name__ == "__main__":
    unittest.main()
