---
name: golang
description: Write idiomatic, maintainable Go - package layout, naming, formatting, error handling, concurrency, comments, and verification, plus designing code for unit testing (dependency seams, test doubles (stubs, fakes, spies), table-driven tests). Use whenever writing, designing, reviewing, or refactoring Go code, including Go tests.
---

# Writing Go Code

Go guidance. It applies on top of
[coding-guidelines.md](../../coding-guidelines.md),
[testing-guidelines.md](../../testing-guidelines.md) and
[behavioral-guidelines.md](../../behavioral-guidelines.md).

- **Before writing or changing Go code**, read
  [go-coding-guidelines.md](go-coding-guidelines.md):
  layout, style and naming, errors, concurrency, performance and
  verification.
- **Before writing or changing any Go type that has dependencies, and
  before writing tests**, read
  [go-testing-guidelines.md](go-testing-guidelines.md): seams, the
  constructor pattern, clocks, test doubles and the test layout.

Report what you ran to verify the change and the result. Don't call the
task done while it fails.
