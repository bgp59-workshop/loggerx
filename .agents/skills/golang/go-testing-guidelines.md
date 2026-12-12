<!-- markdownlint-disable MD010 -- Go code blocks use gofmt tabs -->

# Go Testing Guidelines

Go has no runtime mocking, so testability has to be designed into the
production code. This file shows how to apply
[coding-guidelines.md](../../coding-guidelines.md) (section 7, "Design for
testability") and [testing-guidelines.md](../../testing-guidelines.md) in
Go. Its vocabulary follows the
[Google Go style guide](https://google.github.io/styleguide/go/best-practices#test-double-and-helper-packages).

**Read this file before writing or changing any Go type that has
dependencies, and before writing tests.**

## Seams for the outside world

| Dependency | Seam |
| --- | --- |
| `time.Now`, `time.After`, `time.Sleep`, tickers, timers | `Clock` interface |
| HTTP / TCP calls | small interface over the call actually used (e.g. `Post(...)`) |
| DNS (`net.DefaultResolver.LookupAddr`, ...) | one-method resolver interface |
| `math/rand` (shuffle, jitter) | function value, e.g. `func(n int, swap func(i, j int))` |
| logging | `func(format string, args ...any)` |
| filesystem, env, process, hostname | interface or function value |
| other components (queues, sinks) | interface defined by the consumer |

```go
// addrResolver is the seam for reverse DNS; net.DefaultResolver implements it.
type addrResolver interface {
	LookupAddr(ctx context.Context, addr string) ([]string, error)
}
```

When type `A` depends on the package's own type `B` through an interface,
add a compile-time check next to the interface so that drift breaks the
build instead of the tests: `var _ bAPI = (*B)(nil)`.

## Constructor pattern

Collect the outside-world dependencies in one unexported `xxxDeps` struct.
The exported constructor wires the real implementations; the unexported one
is what the tests call with test doubles.

```go
type senderDeps struct {
	clock    Clock
	resolver addrResolver
	shuffle  func(n int, swap func(i, j int))
	logf     func(format string, args ...any)
}

func defaultDeps() senderDeps {
	return senderDeps{clock: realClock{}, resolver: netResolver{},
		shuffle: rand.Shuffle, logf: log.Printf}
}

func NewSender(q SendQueue, eps []*Endpoint, cfg Config) *Sender {
	return newSender(q, eps, cfg, defaultDeps())
}

func newSender(q SendQueue, eps []*Endpoint, cfg Config, deps senderDeps) *Sender {
	// all logic here; never call time.Now / rand / log directly
}
```

For a type with a single dependency, a second parameter is enough:
`NewRateLimiter(bps)` calls `newRateLimiter(bps, realClock{})`.

Never use package-level variables for dependencies (no `var now = time.Now`
overridden in tests). They break `t.Parallel()`.

## Time

Use one minimal `Clock`, and widen it only when needed:

```go
type Clock interface {
	Now() time.Time
	After(d time.Duration) <-chan time.Time
}

type realClock struct{}

func (realClock) Now() time.Time                         { return time.Now() }
func (realClock) After(d time.Duration) <-chan time.Time { return time.After(d) }
```

Wait with `select` on `clock.After(d)` and a cancel channel, never with
`time.Sleep`. Take `ts := clock.Now()` once per step and pass `ts` down.

## Asserting outputs

Compare stats snapshots with `reflect.DeepEqual`.

## Test doubles

- Write test doubles in `doubles_test.go` in the same package.
- Shared test doubles go in a companion package named after the production
  package with `test` appended (`sender` -> `sendertest`).
- Name local variables so they are clearly test doubles:
  `spyQ := &spyQueue{}`.
- Test helpers call `t.Helper()` first, so failures point at the calling
  line. Call `t.Fatal` only from the test's own goroutine. Elsewhere use
  `t.Errorf` and return.
- Synchronize with goroutines through a `started` channel or a deadline
  helper such as `waitForWaits(t, clock, n)`.
- Test the thin real-transport wrapper against an `httptest.Server`.

## Test layout

Apply the data-driven structure from
[testing-guidelines.md](../../testing-guidelines.md):

- `xxx_test.go` holds the case struct, the runner, and `TestXxx`, which
  loops over the cases with `t.Run(tc.name, ...)`.
- `xxx_cases_test.go` holds the `[]xxxTestCase` table.
- The runner builds the unit with `newXxx(..., deps)`, applies the initial
  state, runs the call, and reports `want/got` for each mismatch.

## Checklist before finishing

- [ ] No direct use of `time.Now/After/Sleep`, `rand.*`, `log.*`, `net.*`
      or `os.*` in logic outside the default-deps wiring and thin wrappers.
- [ ] Every seam is a small consumer-side interface or a function value,
      injected through an unexported constructor.
- [ ] Each package type that another type uses can be replaced by a test
      double in that type's tests, unless it is a plain data type or a
      pure, cheap helper.
- [ ] Test doubles are named by kind or behavior (stub, fake, spy,
      `alwaysFails`), not generically as mocks.
- [ ] No package-level mutable state.
- [ ] Blocking calls take cancellation, and goroutines have a done signal.
- [ ] Tests are table-driven, use hand-written test doubles, and never
      sleep.
- [ ] `go vet ./...` and `go test -race ./...` pass for the changed
      packages, and the validation run is reported.
