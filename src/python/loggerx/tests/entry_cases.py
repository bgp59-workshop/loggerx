"""The test cases of test_entry.py."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from loggerx._internal.levels import (
    LOG_LEVEL_DEBUG,
    LOG_LEVEL_ERROR,
    LOG_LEVEL_INFO,
    LogLevel,
)


class Point:
    """A value with no JSON encoding, written as its text."""

    def __str__(self) -> str:
        return "(1, 2)"


@dataclass
class EntryCase:
    name: str
    desc: str
    msg: str = "request failed"
    level: LogLevel = LOG_LEVEL_ERROR
    comp: str = "myapp.http"
    disable_src: bool = False
    extra: dict[str, Any] | None = None
    want_text: str = ""
    want_json: str = ""


# The fields before msg, as most cases have them, at the time of the
# records of test_entry.py.
_TS = "2026-12-05T11:11:12.345+01:00"
_TEXT = f"ts={_TS} lvl=error comp=myapp.http src=client.py:412"
_JSON = f'{{"ts":"{_TS}","lvl":"error","comp":"myapp.http","src":"client.py:412"'

ENTRY_CASES = [
    EntryCase(
        name="specExample",
        desc="the example of Formats in specs/user-api.md",
        extra={"status": 503, "attempt": 3},
        want_text=f'{_TEXT} msg="request failed" attempt=3 status=503',
        want_json=f'{_JSON},"msg":"request failed","attempt":3,"status":503}}',
    ),
    EntryCase(
        name="noExtra",
        desc="None for extra, and an empty map, write no extra field",
        extra={},
        want_text=f'{_TEXT} msg="request failed"',
        want_json=f'{_JSON},"msg":"request failed"}}',
    ),
    EntryCase(
        name="rootNoComp",
        desc="the root, whose component is empty, writes no comp",
        level=LOG_LEVEL_INFO,
        comp="",
        msg="started",
        want_text=f"ts={_TS} lvl=info src=client.py:412 msg=started",
        want_json=f'{{"ts":"{_TS}","lvl":"info","src":"client.py:412","msg":"started"}}',
    ),
    EntryCase(
        name="disableSrc",
        desc="DisableSrcFile leaves out src",
        level=LOG_LEVEL_DEBUG,
        disable_src=True,
        msg="x",
        want_text=f"ts={_TS} lvl=debug comp=myapp.http msg=x",
        want_json=f'{{"ts":"{_TS}","lvl":"debug","comp":"myapp.http","msg":"x"}}',
    ),
    EntryCase(
        name="emptyMsg",
        desc='an empty msg is written msg="" in plain text',
        msg="",
        want_text=f'{_TEXT} msg=""',
        want_json=f'{_JSON},"msg":""}}',
    ),
    EntryCase(
        name="scalars",
        desc="strings, numbers, booleans and None, as such",
        msg="m",
        extra={
            "s": "abc",
            "i": -7,
            "f": 1.5,
            "t": True,
            "n": None,
            "lvl_enum": LOG_LEVEL_INFO,
        },
        want_text=f"{_TEXT} msg=m f=1.5 i=-7 lvl_enum=4 n=null s=abc t=true",
        want_json=(
            f'{_JSON},"msg":"m","f":1.5,"i":-7,"lvl_enum":4,"n":null,"s":"abc","t":true}}'
        ),
    ),
    EntryCase(
        name="quoting",
        desc="a value empty, or with a space, a quote, = or a control character",
        msg="m",
        extra={
            "empty": "",
            "space": "a b",
            "quote": 'a"b',
            "eq": "a=b",
            "nl": "a\nb",
            "del": "a\x7fb",
            "plain": "a/b-c_d.e@f",
            "unicode": "héllo",
        },
        want_text=(
            f'{_TEXT} msg=m del="a\x7fb" empty="" eq="a=b" nl="a\\nb" '
            'plain=a/b-c_d.e@f quote="a\\"b" space="a b" unicode=héllo'
        ),
        want_json=(
            f'{_JSON},"msg":"m","del":"a\x7fb","empty":"","eq":"a=b","nl":"a\\nb",'
            '"plain":"a/b-c_d.e@f","quote":"a\\"b","space":"a b","unicode":"héllo"}'
        ),
    ),
    EntryCase(
        name="textForms",
        desc="an error, a duration and a value with a text form, as their text",
        msg="m",
        extra={
            "err": ValueError("boom"),
            "d": timedelta(seconds=1.5),
            "p": Point(),
        },
        want_text=f'{_TEXT} msg=m d=0:00:01.500000 err=boom p="(1, 2)"',
        want_json=f'{_JSON},"msg":"m","d":"0:00:01.500000","err":"boom","p":"(1, 2)"}}',
    ),
    EntryCase(
        name="containers",
        desc="lists and maps: JSON in JSON, if they have one, else their text",
        msg="m",
        extra={
            "l": [1, "a", None],
            "m": {"k": [True]},
            "t": (1, 2),
            "bad": [ValueError("x")],
            "nan": [float("nan")],
            "set": {1},
        },
        want_text=(
            f"{_TEXT} msg=m bad=[ValueError('x')] l=\"[1, 'a', None]\" "
            'm="{\'k\': [True]}" nan=[nan] set={1} t="(1, 2)"'
        ),
        want_json=(
            f'{_JSON},"msg":"m","bad":"[ValueError(\'x\')]","l":[1,"a",null],'
            '"m":{"k":[true]},"nan":"[nan]","set":"{1}","t":[1,2]}'
        ),
    ),
    EntryCase(
        name="nonFinite",
        desc="a NaN or an infinity, which JSON cannot encode, as its text",
        msg="m",
        extra={"nan": float("nan"), "inf": float("-inf")},
        want_text=f"{_TEXT} msg=m inf=-inf nan=nan",
        want_json=f'{_JSON},"msg":"m","inf":"-inf","nan":"nan"}}',
    ),
    EntryCase(
        name="clash",
        desc="an extra key equal to a key of Fields is prefixed with extra., "
        "as many times as needed",
        msg="m",
        extra={
            "msg": 1,
            "extra.msg": 2,
            "ts": 3,
            "lvl": 4,
            "comp": 5,
            "src": 6,
        },
        want_text=(
            f"{_TEXT} msg=m extra.comp=5 extra.extra.msg=1 extra.lvl=4 "
            "extra.msg=2 extra.src=6 extra.ts=3"
        ),
        want_json=(
            f'{_JSON},"msg":"m","extra.comp":5,"extra.extra.msg":1,"extra.lvl":4,'
            '"extra.msg":2,"extra.src":6,"extra.ts":3}'
        ),
    ),
    EntryCase(
        name="mixedKeyTypes",
        desc="a key that is not a string does not lose the entry",
        msg="m",
        extra={"b": 2, 1: "x", "a": None},  # type: ignore[dict-item]
        want_text=f"{_TEXT} msg=m 1=x a=null b=2",
        want_json=f'{_JSON},"msg":"m","1":"x","a":null,"b":2}}',
    ),
    EntryCase(
        name="msgNewline",
        desc="a newline in msg is escaped: an entry never spans two lines",
        msg="a\nb",
        want_text=f'{_TEXT} msg="a\\nb"',
        want_json=f'{_JSON},"msg":"a\\nb"}}',
    ),
    EntryCase(
        name="compQuoted",
        desc="a component with a space is quoted, as any value",
        comp="my app",
        msg="m",
        want_text=f'ts={_TS} lvl=error comp="my app" src=client.py:412 msg=m',
        want_json=(
            f'{{"ts":"{_TS}","lvl":"error","comp":"my app",'
            '"src":"client.py:412","msg":"m"}'
        ),
    ),
]

# Every level, with the name written in lvl.
LEVEL_NAMES = [
    (LogLevel(i), name)
    for i, name in enumerate(
        ["panic", "fatal", "error", "warning", "info", "debug", "trace"]
    )
]
