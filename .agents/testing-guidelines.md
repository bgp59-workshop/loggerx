# Test Coding Guidelines For LLMs

- Use the terminology from
  [Software Engineering at Google, ch. 13](https://abseil.io/resources/swe-book/html/ch13.html#basic_concepts).
  A **test double** is an object or function that can stand in for a real
  implementation in a test. Choose the kind that fits the need, and name it
  by that kind rather than calling every double a "mock":
  - **stub**: returns canned values and has no behavior of its own
  - **fake**: a lightweight, working implementation (an in-memory store, a
    manual clock)
  - **spy**: records the calls it receives so the test can verify them
  - **mock**: verifies interactions against preprogrammed expectations; use
    only when the repository already uses a mocking framework

- Prefer data-driven unit tests structured as follows:

  - A test case definition/object with:
    - a short name that is suitable for regex matching
    - a longer description
    - the initial state data
    - the input or condition data
    - test double behavior data, such as stub return values or fake dependency state
    - the expected final state
    - the expected output or return value

  - A test runner that:
    - accepts a test case as input
    - creates the object under test
    - sets the desired initial state
    - creates the required test doubles (stubs, fakes, spies) to simulate the environment the object interacts with
    - invokes the relevant function or method
    - reports the outcome in want/got format

  - A test function recognized by the language framework (typically by naming convention) that iterates through the list of test cases and invokes the runner for each one

  - Separate test cases for different aspects of the unit under test when needed, but prefer a shared test case and runner pattern when one setup can cover multiple behaviors

  - Prefer keeping the test case definition and runner in one file, while storing the individual test cases in a separate file that is imported or referenced by the first

- Add or update tests for new behavior, bug fixes, and regressions.
- Cover expected success cases, failure cases, and relevant edge cases.
- For bugs, add a regression test that fails before the fix.
- Keep tests isolated, deterministic, and independent of network services.
- Follow the repository’s existing test framework, naming, and fixture conventions.
- Do not remove or weaken tests to make a change pass.
- Run targeted tests for the changed behavior and report the validation performed.
- Consider the task complete only when the relevant tests pass.

## Test doubles

- Write test doubles by hand. Do not use a mocking framework unless the
  repository already uses one.
- Keep test doubles next to the tests. When the tests of several packages
  share them, put them in a companion test-only package. Do not export test
  doubles from the production package itself.
- Common kinds:
  - **Stubs**: return canned replies. A scripted stub holds a list of
    replies and returns them in order. Once the replies run out, it repeats
    the last one.
  - **Spies**: append each call's arguments to a list. Expose a snapshot
    or counts method that copies under a lock.
  - **Fake clock**: `Now()` returns a manual time. `Advance(d)` moves it.
    `After(d)` records `d`, then either fires at once after advancing (in
    instant mode) or never fires (in blocking mode, so the test fires an
    event instead). Record every requested wait so a test can assert on the
    durations (it is also a spy).
- Naming:
  - Name a test double after the behavior it simulates when that behavior
    is fixed: `alwaysAccepts`, `alwaysFails`, not `mockQueue`.
  - When a package doubles several types, include the kind and the type:
    `stubResolver`, `spyQueue`, `fakeClock`.
  - Name local variables so they are clearly test doubles, not production
    values: `spyQ`, not `q`.
- Make test doubles thread-safe whenever the unit under test calls them
  from more than one thread.
- Use small constructor helpers for stub replies (`ok(ip)`, `connErr()`) so
  the case tables stay readable.

## Synchronization and transports

- Never sleep in tests. To synchronize with a worker, use a "started"
  signal or poll a recorded count with a short deadline helper (e.g.
  `waitForWaits(clock, n)`).
- For the thin real-transport wrapper, connect the real client to a local
  test server acting as a test double of the backend, instead of doubling
  the client.
