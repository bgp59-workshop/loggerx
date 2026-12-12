# loggerx

A structured logger with the same API and configuration, and similar
entries, in Go, Python and C++: `key=value` or JSON entries, child loggers
named after their component, and a size-rotated log file. It is built on
logrus and lumberjack in Go, the standard `logging` package in Python, and
spdlog in C++.

```text
ts=2026-12-05T11:11:12.345+01:00 lvl=error comp=myapp.http src=client.go:412 msg="request failed" attempt=3 status=503
```

## User API

The API of each language, for the code that uses the package:

- C++: TBD
- Go: [Go API](docs/GoAPI.md), generated from the package's doc comments,
  and the [examples](src/go/loggerx/examples/)
- Python: [Python API](docs/PythonAPI.md), generated from the package's
  docstrings, and the [examples](src/python/loggerx/examples/)

## Specifications

The [specifications](specs/README.md) describe the user API in
language-neutral terms, its examples, and the layout of the project. The
[User API](specs/user-api.md) is also the users' reference until each
language has its own.

## Contributing Coding Agents

The coding agents that contributed to the project, and what each one did,
are in [agent-contribution.md](agent-contribution.md).
