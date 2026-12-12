# loggerx Specifications

This folder holds the basis for agentic coding: the documents that an agent,
or a person, reads before implementing the `loggerx` package in a given
language. They describe what its users see, and where its files go. How
each language builds the package is in its code.

## Documents

| Document | Describes | Audience |
| -------- | --------- | -------- |
| [User API](user-api.md) | the contract: the exportable names and their behavior, the log entries, the log file, the logging library of each language, and the translation into each language | the package's users, and its implementers |
| [Examples](examples.md) | the examples of the user API that every language implements, as standalone programs | implementers, and users learning the package |
| [Project Layout](project-layout.md) | where each kind of file goes, the products, the releases, and how to import the package | implementers, and users importing the package |

## How The Documents Relate

When the code and the [User API](user-api.md) disagree, the
[User API](user-api.md) wins. Report the conflict so that it can be fixed.

## Reading Order

1. [User API](user-api.md), starting with its
   [Quick Start](user-api.md#quick-start).
2. [Examples](examples.md), before writing them.
3. [Project Layout](project-layout.md), before adding files.

## Using The Specifications For Agentic Coding

The rules for coding from these specifications are in the project's
[AGENTS.md](../AGENTS.md).

## Terminology

- **Package**: a unit of source code that a language builds, versions and
  imports as one: a Go module, a Python distribution package, a C++
  library target. In the specifications, _the package_ means `loggerx`.
- **Scope** of a name:

  | scope | accessible from |
  | ----- | --------------- |
  | _exportable_ | outside the package, i.e. the user's code |
  | _internal_ | inside the package only |

  The exportable names are exactly those of the [User API](user-api.md);
  every other name is internal.

## Conventions

- Names in `code` font are specification names: types, methods, attributes,
  constants and configuration keys. They keep their spelling across
  documents.
- The notation of signatures is that of the User API's
  [Conventions](user-api.md#conventions).
