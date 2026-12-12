# Instructions For Agentic Coding

## Coding Guidelines

Details in [Coding Guidelines](.agents/coding-guidelines.md). The
project-specific instructions below take precedence over it and over the
language skills.

`.agents/` is generic and project-agnostic: it holds guidelines and skills
that apply to any project. Put anything specific to this project in this
file, not under `.agents/`.

## Project Specifics

### Start from the spec

- The [User API](specs/user-api.md) is the contract: read it before you
  write code.
- Translate names and errors as described in its [Language
  Mapping](specs/user-api.md#language-mapping).
- Keep the generic names recognizable. Don't rename a spec concept to
  something more idiomatic-sounding. Spec names take precedence over the
  language's naming conventions.
- Keep public identifiers to what the spec makes public.
- The code documents the implementation: in the doc comment of each type
  and of each non-obvious function, say how it maps onto the logging
  library, and link to the User API section it implements.
- Where the library differs from the User API, keep the library's behavior
  if the User API allows it, e.g. in [Fields](specs/user-api.md#fields) or
  [Log File](specs/user-api.md#log-file), and adapt it otherwise.
- If the spec is ambiguous or conflicts with the language's idioms or with
  the library, say so and ask. Don't silently diverge.

### The package

`loggerx` is one package, in the sense of
[Terminology](specs/README.md#terminology), with two parts:

- **Internal part**: the implementation, on top of the language's logging
  library. Its names are _internal_: the user's code cannot reach them.
- **Exportable part**: the [User API](specs/user-api.md), i.e. the
  _exportable_ names. It is the only part the user's code imports, and it
  is implemented on top of the internal part.

| Language | Internal part | Exportable part |
| -------- | ------------- | --------------- |
| Go | one package under the module's `internal/` directory, which defines the exportable names too | the module's root package, which re-exports them: type aliases, constants, variables, and functions that call the internal ones |
| Python | the subpackage `loggerx._internal` | `loggerx/__init__.py`, which imports the exportable names and lists them in `__all__` |
| C++ | private headers and sources, in `loggerx::internal`, which may include spdlog's headers | the public headers under `include/loggerx/`, in `loggerx`, which never include spdlog's headers |

Don't split the implementation into separate packages. This overrides the
rule of the coding guidelines that keeps a package small.

### Dependencies

Each language depends on its logging library, as listed in the
[Overview](specs/user-api.md#overview), and on nothing else outside
its standard library. Pin the version of each library in the build file.

### Version

The project's version is in the [`SEMVER`](SEMVER) file at the root; see
[Project Layout](specs/project-layout.md). Builds, build files, e.g.
`pyproject.toml` and `CMakeLists.txt`, releases and tags take it from
there: don't write the version anywhere else.

### Performance

The logger is not on its users' hot paths, but a disabled level must stay
cheap: a read of the level and one comparison, before anything is
formatted, so that `Debug` and `Trace` calls can stay in the code. Use the
library's own level check, e.g. logrus's `IsLevelEnabled`, `logging`'s
`isEnabledFor` and spdlog's `should_log`.

### Examples

Write every example of [Examples](specs/examples.md), as its
[Layout](specs/examples.md#layout) and [Rules](specs/examples.md#rules)
say.

## Compilers And Interpreters

- use `python`, `python3`, `pip`, `pip3` and in general all Python related
  commands from `.conda-env/bin` if the path exists.

## Layout

Put each kind of file where [Project Layout](specs/project-layout.md) says:
sources, specifications, documentation, builds, releases, proofs of
concept, and the agent guidelines and skills.

## Mentions

[agent-contribution.md](agent-contribution.md), at the project root,
records the coding agents that contributed to the project: a section per
agent, a subsection per model, with the time of its last change and the
kinds of its contribution, e.g. code generation, review or documentation.
The [contribution skill](.agents/skills/contribution/SKILL.md) gives its
format and how to update it.

Updating it is a **prompted action, not an automated one**: an agent
evaluates its contribution, and updates its own subsection, only when the
user asks, typically at the end of a session. It does not update the file
on its own initiative, nor with every change. The other files have no
such record.
