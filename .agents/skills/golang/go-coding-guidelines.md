# Go Coding Guidelines

How to apply [coding-guidelines.md](../../coding-guidelines.md) and
[behavioral-guidelines.md](../../behavioral-guidelines.md) in Go.
For testable design and tests, see
[go-testing-guidelines.md](go-testing-guidelines.md).

## Project layout

- Don't create a new module unless the task asks for one.

## Style

- Format with `gofmt`. Group imports as stdlib, then third-party.
- Use `any`, `min`, `max`, range-over-int and other features of the Go
  version in `go.mod`.
- Every exported identifier gets a doc comment that starts with its name.
- Mark separate parts of a long file with a `// ----` rule and a short
  heading comment.

### Naming

Follow the
[Google Go style guide](https://google.github.io/styleguide/go/decisions#naming).
Names mandated by a spec or an existing API take precedence.

- Use `MixedCaps` or `mixedCaps`, never underscores. Keep initialisms in a
  single case: `URL`, `ID`, `HTTPClient`, `serverURL`, not `Url` or `Id`.
- Use short, lowercase, single-word package names with no underscores and
  no `util`, `common` or `helper`. Don't repeat the package name in its
  identifiers: `sender.New`, or `sender.Config`, not `sender.SenderConfig`.
- Use receiver names of one or two letters, usually the type's initial,
  and keep them consistent across all methods of a type. Never use `this`
  or `self`.
- Name a getter after the value, with no `Get` prefix: `Count()`, not
  `GetCount()`. Name a setter `SetCount()`.
- Name a one-method interface after its method plus `-er` when that reads
  naturally (`Resolver`). Otherwise use a noun for the role (`Clock`).
- Name sentinel errors `ErrXxx` and error types `XxxError`.
- Name tests `TestXxx` after the unit under test, and table cases with
  short names that work in a `-run` regex.

## Errors

- Return `error` as the last result.
- Define the error conditions callers branch on as sentinel errors (`var ErrClosed =
  errors.New("...")`) or typed errors. Check them with `errors.Is` and
  `errors.As`.
- Wrap with context using `fmt.Errorf("doing x: %w", err)`.
- Panic only on programmer errors that the documented contract rules out, and say so in
  the doc comment.
- Classify outcomes as `type outcome int` with `iota` constants.

## Concurrency

- Pass cancellation through `context.Context`.
- Prefer a `sync.Mutex` with plain fields. Use channels where they model
  the flow of data or signals, and atomics only for simple counters on hot
  paths.
- Mark the guarding lock with a `// mu` comment on the field.
- Code must be clean under `go test -race`.

## Performance

- Avoid `fmt` in hot loops.
- Benchmarks are `BenchmarkXxx` functions.

## Verify before finishing

From the module root, for the changed packages:

```sh
gofmt -l .                # must print nothing
go vet ./...
go test -race ./...
```
