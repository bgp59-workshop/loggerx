package logger

import (
	"errors"
	"math"
	"time"
)

// stringer has a text form, and no JSON encoding of its own.
type stringer struct{ n int }

func (s stringer) String() string { return "stringer" }

var (
	nilErr   *LoggerError
	nilMap   map[string]int
	nilSlice []int
	nilFunc  func()
)

var entryTestCases = []entryTestCase{
	{
		name: "rootText",
		desc: "a root's entry has no comp",
		call: LogLevelInfo, msg: "started",
		want: `ts="` + fixedTS + `" lvl=info msg=started`,
	},
	{
		name:  "childText",
		desc:  "ts, lvl, msg, then comp and the extra keys sorted together",
		comps: []string{"myapp", "+http"}, call: LogLevelError, msg: "request failed",
		extra: []map[string]any{{"status": 503, "attempt": 3}},
		want:  `ts="` + fixedTS + `" lvl=error msg="request failed" attempt=3 comp=myapp.http status=503`,
	},
	{
		name:  "childJSON",
		desc:  "every key sorted in JSON",
		comps: []string{"myapp", "+http"}, call: LogLevelError, msg: "request failed", useJSON: true,
		extra: []map[string]any{{"status": 503, "attempt": 3}},
		want:  `{"attempt":3,"comp":"myapp.http","lvl":"error","msg":"request failed","status":503,"ts":"` + fixedTS + `"}`,
	},
	{
		name:  "absoluteComp",
		desc:  "a comp without + replaces the parent's",
		comps: []string{"myapp", "other"}, call: LogLevelWarning, msg: "m",
		want: `ts="` + fixedTS + `" lvl=warning msg=m comp=other`,
	},
	{
		name:  "plusUnderRoot",
		desc:  "+name under an empty component is name",
		comps: []string{"+db"}, call: LogLevelInfo, msg: "m",
		want: `ts="` + fixedTS + `" lvl=info msg=m comp=db`,
	},
	{
		name: "disabled",
		desc: "an entry below the level is not written",
		call: LogLevelDebug, msg: "hidden",
	},
	{
		name:  "traceEnabled",
		desc:  "every level is written at trace",
		level: LogLevelTrace, call: LogLevelTrace, msg: "m",
		want: `ts="` + fixedTS + `" lvl=trace msg=m`,
	},
	{
		name:  "clashText",
		desc:  "extra keys equal to the fields' keys are prefixed with fields.",
		comps: []string{"c"}, call: LogLevelInfo, msg: "m",
		extra: []map[string]any{{"ts": 1, "lvl": 2, "msg": 3, "comp": 4, "src": 5}},
		want: `ts="` + fixedTS + `" lvl=info msg=m comp=c fields.comp=4 fields.lvl=2 fields.msg=3 ` +
			`fields.src=5 fields.ts=1`,
	},
	{
		name:  "clashJSON",
		desc:  "extra keys equal to the fields' keys are prefixed with fields. in JSON",
		comps: []string{"c"}, call: LogLevelInfo, msg: "m", useJSON: true,
		extra: []map[string]any{{"msg": 3, "comp": 4}},
		want:  `{"comp":"c","fields.comp":4,"fields.msg":3,"lvl":"info","msg":"m","ts":"` + fixedTS + `"}`,
	},
	{
		name: "emptyMsgText",
		desc: "an empty msg is left out in plain text, as logrus's TextFormatter does",
		call: LogLevelInfo, msg: "",
		want: `ts="` + fixedTS + `" lvl=info`,
	},
	{
		name: "emptyMsgJSON",
		desc: "an empty msg is written in JSON",
		call: LogLevelInfo, msg: "", useJSON: true,
		want: `{"lvl":"info","msg":"","ts":"` + fixedTS + `"}`,
	},
	{
		name:  "clashTakenText",
		desc:  "a prefixed key that extra holds already is prefixed again, so that no value is lost",
		comps: []string{"c"}, call: LogLevelInfo, msg: "m",
		extra: []map[string]any{{"comp": "a", "fields.comp": "b", "msg": "c", "fields.msg": "d", "logrus_error": "e"}},
		want: `ts="` + fixedTS + `" lvl=info msg=m comp=c fields.comp=b fields.fields.comp=a fields.fields.msg=c ` +
			`fields.logrus_error=e fields.msg=d`,
	},
	{
		name:  "clashTakenJSON",
		desc:  "a prefixed key that extra holds already is prefixed again in JSON",
		comps: []string{"c"}, call: LogLevelInfo, msg: "m", useJSON: true,
		extra: []map[string]any{{"ts": 1, "fields.ts": 2}},
		want:  `{"comp":"c","fields.fields.ts":1,"fields.ts":2,"lvl":"info","msg":"m","ts":"` + fixedTS + `"}`,
	},
	{
		name: "onlyFirstExtra",
		desc: "only extra[0] is used",
		call: LogLevelInfo, msg: "m",
		extra: []map[string]any{{"a": 1}, {"b": 2}},
		want:  `ts="` + fixedTS + `" lvl=info msg=m a=1`,
	},
	{
		name: "valuesText",
		desc: "values in plain text: their text form, nil as null, quoted as Go strings",
		call: LogLevelInfo, msg: "line1\nline2",
		extra: []map[string]any{{
			"nil": nil, "nilerr": nilErr, "err": errors.New("boom"), "dur": 1500 * time.Millisecond,
			"list": []int{1, 2}, "map": map[string]int{"a": 1}, "b": true, "f": 1.5, "s": "a b",
			"nilmap": nilMap, "nilslice": nilSlice, "nilfunc": nilFunc,
		}},
		want: `ts="` + fixedTS + `" lvl=info msg="line1\nline2" b=true dur=1.5s err=boom f=1.5 ` +
			`list="[1 2]" map="map[a:1]" nil=null nilerr=null nilfunc=null nilmap=null nilslice=null s="a b"`,
	},
	{
		name: "valuesJSON",
		desc: "values in JSON: JSON encoding, text form for errors, Stringers and what has no encoding",
		call: LogLevelInfo, msg: "line1\nline2", useJSON: true,
		extra: []map[string]any{{
			"nil": nil, "nilerr": nilErr, "err": errors.New("boom"), "dur": 1500 * time.Millisecond,
			"list": []int{1, 2}, "map": map[string]int{"a": 1}, "b": true, "f": 1.5, "s": "<a>",
			"nan": math.NaN(), "str": stringer{1}, "struct": struct{ A int }{1},
			"nilmap": nilMap, "nilslice": nilSlice, "nilfunc": nilFunc,
		}},
		want: `{"b":true,"dur":"1.5s","err":"boom","f":1.5,"list":[1,2],"lvl":"info","map":{"a":1},` +
			`"msg":"line1\nline2","nan":"NaN","nil":null,"nilerr":null,"nilfunc":null,"nilmap":null,` +
			`"nilslice":null,"s":"<a>","str":"stringer",` +
			`"struct":{"A":1},"ts":"` + fixedTS + `"}`,
	},
}
