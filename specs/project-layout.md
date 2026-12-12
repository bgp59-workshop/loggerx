# loggerx Project Layout

Where each kind of file goes, and how the package is imported from GitHub.
Paths are relative to the project root.

| Path | What | Purpose |
| ---- | ---- | ------- |
| `.agents/` | Agent guidelines and skills | The generic, project-agnostic guidelines and skills shared by the coding agents; see its [README](../.agents/README.md). The project-specific instructions go in [AGENTS.md](../AGENTS.md), not here. |
| `.claude/`, `.codex/`, `.github/` | Agent adapters | Each agent's own view of `.agents/`: symlinks to its files, e.g. `.claude/skills/specs` -> `../../.agents/skills/specs`, or wrappers that add a tool's frontmatter. Their agent files are edited through `.agents/` only; see its [README](../.agents/README.md). |
| `agent-contribution.md` | Agent contributions | The coding agents that contributed to the project, and what each one did; see [AGENTS.md](../AGENTS.md#mentions). |
| `build/PRODUCT/LANG[--COMPILER]/PLATFORM/SEMVER/` | Build | The build area. A directory per version keeps the outputs of different versions apart. |
| `docs/` | Documentation | The API reference, user guides and tutorials, and the reference configuration file, [logger-config-reference.yaml](../docs/logger-config-reference.yaml). |
| `local/poc/POC_NAME/LANG/AGENT/MODEL/` | Proof of concept | Quick prototypes, e.g. one feature running against test doubles. A directory per agent and model allows their results to be compared. |
| `release/PRODUCT--LANG[--COMPILER]--PLATFORM--SEMVER.SUFFIX` | Release | The release archives, e.g. the C++ archive; see [Releases](#releases). |
| `release/PACKAGE-VERSION-py3-none-any.whl` | Release | The Python wheel, named as the [wheel standard](https://packaging.python.org/en/latest/specifications/binary-distribution-format/) requires, since `pip` refuses any other name; `VERSION` is `SEMVER` without its build ID suffix. See [Releases](#releases). |
| `SEMVER` | Version | The project's version, on one line, in [semver](https://semver.org) form without a build ID, e.g. `0.0.1`: the only place where it is written. The builds, the build files, the releases and their tags take it from there; see the `SEMVER` placeholder. |
| `specs/` | Specifications | The user API, the examples and the project layout; see the [index](README.md). |
| `src/LANG/PACKAGE/` | Source | The source code of one package in one language, with its build file: `go.mod`, `pyproject.toml` or `CMakeLists.txt`. |
| `src/LANG/PACKAGE/examples/EXAMPLE/` | Examples | One standalone program per example; [Examples](examples.md) gives the names and the files. Not released. |

`build/`, `local/` and `release/` hold generated or local files: they are
never committed, and `.gitignore` excludes them.

## Products

A product is a deliverable: what is built and released. It is made of one
or more packages of this project, in the sense of
[Terminology](README.md#terminology), and of external ones. A
package may belong to several products.

| Product | Packages | Delivers |
| ------- | -------- | -------- |
| `loggerx` | `loggerx` | the logger's API in one language: for Go, the module's source; for Python, a wheel; for C++, an archive of the static library and its headers; see [Releases](#releases) |

## Placeholders

Write placeholder values in lowercase and URL safe, with `-` in place of
spaces. A value never contains `--`: where several placeholders share one
file or directory name, `--` separates them, so that each value may contain
`-`.

| Placeholder | Value | Example |
| ----------- | ----- | ------- |
| `AGENT` | the coding agent | `claude-code` |
| `COMPILER` | the compiler: present for languages with more than one compiler in use (C++), absent for the others (Go, Python), together with its `--` | `gcc`, `clang` |
| `EXAMPLE` | the name of an example; see [Examples](examples.md) | `quick-start` |
| `LANG` | the language | `go`, `python`, `cpp` |
| `MODEL` | the agent's model | `opus-5.5` |
| `PACKAGE` | the package's name, in the sense of [Terminology](README.md#terminology), in the language's spelling, e.g. `-` -> `_` in Python | `loggerx` |
| `PLATFORM` | the target OS and hardware architecture, in Go's spelling, `GOOS-GOARCH`, for every language, so that all the products name a platform the same way, e.g. Go's `linux/arm64` becomes `linux-arm64`; `noarch` if the build doesn't depend on them | `linux-arm64`, `darwin-arm64`, `noarch` |
| `POC_NAME` | a short name for the proof of concept, e.g. the feature it tries | `rotation` |
| `PRODUCT` | the product's name; see [Products](#products) | `loggerx` |
| `SEMVER` | the version of the [`SEMVER`](../SEMVER) file, with an optional build ID suffix that the build appends, with `+` replaced by `~`, since `+` is not URL safe: in a query string it means a space | `1.2.0`, `1.2.0~42` |
| `SUFFIX` | the archive's file extension: `zip` for Windows builds, `tgz` for the others | `tgz`, `zip` |

## Releases

A release takes its version from the `SEMVER` file: the file is set to
the new version, and committed, before the release is tagged. A release
`SEMVER` is a [GitHub
Release](https://github.com/bgp59/loggerx/releases) named
`vSEMVER`, e.g. `v1.2.0`, whose assets are the files of `release/` for that
version:

| Language | Asset | Example |
| -------- | ----- | ------- |
| Go | none: Go builds the module from its source | |
| Python | the wheel, one for every platform, since the package is pure Python | `loggerx-1.2.0-py3-none-any.whl` |
| C++ | an archive per compiler and platform | `loggerx--cpp--gcc--linux-amd64--1.2.0.tgz` |

A C++ archive holds a single directory, named as the archive without its
`.SUFFIX`, with the files the user's build needs:

```text
loggerx--cpp--gcc--linux-amd64--1.2.0/
├── include/loggerx/      # the public headers
├── lib/libloggerx.a      # the static library, loggerx.lib on Windows
└── LICENSE
```

The library is static only: it is linked into the user's binary, so the
user's program needs no file of the package at run time. The archive has
no CMake package configuration: the user's build adds `include/` to its
include path and links `lib/libloggerx.a`, in C++20, built with the
archive's compiler. spdlog, the [library](user-api.md#overview) that the
package is built on, is compiled into `libloggerx.a`, and the public
headers do not include it: the user's build needs no spdlog of its own. A
user's build that links spdlog too uses the version that `loggerx` pins in
its `CMakeLists.txt`, also given in the release's notes: the two copies of
spdlog then hold the same code.

A release is tagged twice, on the same commit:

- `vSEMVER`, e.g. `v1.2.0`, the tag of the GitHub Release;
- `src/go/loggerx/vSEMVER`, e.g. `src/go/loggerx/v1.2.0`, for Go, which
  looks for the tags of a module in a subdirectory under the subdirectory's
  path. `go get ...@v1.2.0` resolves it.

## Importing From GitHub

The repository is `github.com/bgp59/loggerx`. Go imports the
module from its source; Python and C++ install the assets of a
[release](#releases), downloaded from
`https://github.com/bgp59/loggerx/releases/download/vSEMVER/`:

| Language | Import |
| -------- | ------ |
| Go | the module `github.com/bgp59/loggerx/src/go/loggerx`, e.g. `go get github.com/bgp59/loggerx/src/go/loggerx@v1.2.0` |
| Python | `pip install https://github.com/bgp59/loggerx/releases/download/v1.2.0/loggerx-1.2.0-py3-none-any.whl` |
| C++ | download the archive of the compiler and platform, e.g. `https://github.com/bgp59/loggerx/releases/download/v1.2.0/loggerx--cpp--gcc--linux-amd64--1.2.0.tgz`, unpack it, then add its `include/` to the include path and link its `lib/libloggerx.a` |

From major version `2`, the Go module path ends with `/vMAJOR`, e.g.
`github.com/bgp59/loggerx/src/go/loggerx/v2`, as Go requires.
