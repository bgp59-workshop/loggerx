# Coding Guidelines For LLMs

- Write code with clear seams and dependencies that are easy to unit test.
- Keep behavior deterministic and avoid unnecessary global state.
- Prefer small, focused functions with explicit inputs and outputs.
- Avoid excessive function fragmentation; aim for a balance between modularity
  and performance.
- Follow [Testing Guidelines](testing-guidelines.md)

Language-specific guidance lives in the language skills, e.g.
[golang](skills/golang/SKILL.md). It applies on top of this file.

## Layout and dependencies

- Keep a package or module to one component and its private helpers.
- Add third-party dependencies only when the task needs them.
  Prefer the standard library.

## Style

- Keep public identifiers to what callers need. Everything else is
  private.
- Write comments that explain *why*, referring to the design or spec where
  one exists. Don't restate the code. Every public identifier gets a doc
  comment.
- Mark separate parts of a long file with a rule comment and a short
  heading.
- Keep a variable name's length in proportion to its scope: `i` or `b` in
  a short loop, a descriptive name for a field or module-level value.
  Don't put the type in the name (`endpoints`, not `endpointList`).

## Errors and outputs

- Handle or return each error once. Don't both log and return it.
- Define the error conditions callers branch on as distinct error values
  or types. Never match error strings.
- Add context when wrapping an error, when a caller benefits from it.
- Don't crash on bad input or runtime conditions. Abort only on programmer
  errors that the documented contract rules out (e.g. an empty list
  documented as forbidden), and say so in the doc comment.
- Return results and errors instead of only logging them. Logging goes
  through an injected logger.
- Classify outcomes as enums when the logic branches on them. A test case
  can then name the expected outcome.
- Expose counters and stats through a snapshot method that returns a copy.

## Concurrency

- Make every thread's or goroutine's lifetime explicit: who starts it, how
  it is told to stop, and how its exit is observed. No fire-and-forget
  workers.
- Pass cancellation explicitly into every blocking call, including the
  calls that go through seams.
- Keep critical sections short, and never block on I/O while holding a
  lock. Next to each shared field, comment which lock guards it or which
  thread owns it. Tests that read internal state take the same lock or use
  a snapshot method.
- Separate the **decision** (pure function: state + input -> new state +
  action) from the **loop** (worker that blocks, calls the decision, and
  performs the action). Most tests then target the decision with no
  concurrency at all.
- Iterate maps in a deterministic order when output depends on the order
  (keep a creation-order key list, or sort the keys).
- Code must be clean under the language's race detector, where one exists.

## Time

- Get time only from an injected clock.
- Never sleep in logic. Wait on a timer from the clock and a cancel
  signal, so tests can fire or block the wait.
- Take timestamps once per step and pass them down. Helpers that receive a
  timestamp are pure and trivial to test.
- Durations and intervals are configuration parameters, never constants
  buried in logic.

## Design for testability

Code must be designed for unit testing from the start. The goal: every unit
can be driven by a test that is **deterministic, fast, and offline**,
without sleeping, without real sockets, and without global state.

### Find the outside world first

Before writing a type, list everything it touches that a test cannot
control: time and timers, network calls, DNS, randomness (shuffle, jitter),
logging, filesystem, environment, process and hostname, and other
components (queues, sinks). Each item becomes a seam where a test double
can be substituted.

- Pure computation (parsing, encoding, size math) needs no seam. Test it
  directly.
- Timeouts that belong to the real transport (dial, TLS, HTTP request
  deadlines) may use the real clock **inside** a thin wrapper. Keep the
  wrapper thin enough that it needs only a few tests against a local test
  server, and put the logic above it behind the seam.

### Seams: small, private, owned by the consumer

- Declare the interface in the package that **uses** it, holding only the
  methods that package calls. Do not mirror a whole standard-library or
  third-party type.
- Keep it private unless other packages must provide implementations.
- Note in a comment what implements it in production.
- Use a function value instead of an interface when the dependency is one
  function and holds no state (shuffle, logf, now).
- Do not create a seam before there is a real need for one. A test that
  needs to substitute a test double is a real need. Don't add seams "just
  in case".

### Make the package's own types replaceable by test doubles

This is a strong preference, not an absolute rule. When type `A` uses type
`B` in production, a test of `A` should be able to substitute a test double
for `B`. Design both sides for that:

- `A` depends on `B` through an interface that `A`'s package declares,
  holding only the methods `A` calls. `A` receives it through its
  constructor and never constructs `B` itself.
- `B` exposes its behavior only through methods. `A` must not read or write
  `B`'s fields, and must not need `B`'s concrete type.
- `B`'s methods take and return values that a test double can produce:
  plain data types, interfaces or error values. Avoid returning concrete
  types that only the real `B` can build.

Exceptions, where using the real `B` in `A`'s tests is fine:

- `B` is a value or data type with no behavior worth doubling (a batch, a
  config struct, a stats snapshot).
- `B` is pure, fast and deterministic, and owns no threads, I/O or time.
  Using it for real does not make `A`'s tests slower, flaky or harder to
  set up.

If you take an exception, use the real `B` directly. Don't add an
interface that no test needs.

### Constructor pattern: public defaults, private injection

- Collect the outside-world dependencies in one private deps structure.
- The public constructor wires the real implementations. A private
  constructor accepts the deps and is what the tests call with test
  doubles. Production callers never see the seams.
- Never read module-level mutable variables for dependencies (no global
  `now` function overridden in tests). They leak between tests and break
  parallel tests.
- Components that are collaborators, not the outside world (a queue the
  component consumes), are plain constructor parameters typed as interfaces.

## Performance

Clarity comes first, but hot paths matter.

- Avoid allocations in per-item paths on hot paths: reuse buffers,
  preallocate collections whose size is known, and avoid string formatting
  in hot loops.
- Don't optimize without a reason. When performance is the reason, add a
  benchmark and report the before and after numbers.

## Verify before finishing

- Run the formatter, the linter or vet tool, and the tests (with the race
  detector where available) for the changed code.
- Report what you ran and the result. If something fails, report it with
  the output. Don't call the task done while it fails.
