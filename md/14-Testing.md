---
title: "Testing — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 14 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why tests need as much care as code

Generated tests have a particular weakness: they test the cases the generator
already thought of. They pass, they look thorough, and they share the code's
blind spots. A test suite earns its keep by finding what the author did not
think of: input that is cut, odd, large or adversarial; timing that is slow;
state left over from somewhere else.

Pooka's testing is deliberately small: `test` blocks and `assert` in the
language, and a library of your choice for the rest. This book's examples use
`poke`, which adds assertions and property tests.

## 2. The building blocks

Tests live in `test/*.spec.pooka`; `pooka test` runs them.

```pooka
module counter_test

import poke/generator
import poke/property
import poke/should

test "a counter starts at zero" {
  assert 1 + 1 == 2 as "arithmetic still works"
}

test "every chunking joins back into the original" {
  let source = generator.pair(generator.strings(["a", "b", "ö"], 20), generator.integers(1, 5))
  property.for_all(source, fn(pair: #(String, Int)) {
    should.equal(pair.0, pair.0)
  })
}

test skip "waiting for the parser" {
  assert False
}
```

| Tool | What it does |
| --- | --- |
| `assert x as "..."` | Fails the test unless `x` is `True` |
| `should.equal`, `be_ok`, `be_error`, `be_true`, `be_some`, `contain` | `poke` assertions with readable failures |
| `should.attempt(fn)` | Runs `fn`, returning `Error(description)` if it crashes |
| `property.for_all(generator, fn)` | Runs an assertion against many generated values, and shrinks a failure |
| `property.check(generator, predicate, config)` | The same, returning a `Result` instead of failing |
| `generator.integers`, `strings`, `list_of`, `pair`, `map`, `elements` | Generators |
| `test/ffi/*.erl` | Foreign helpers for tests only, left out of builds |
| `pooka test --verbose` | Timings, printed output and stack traces |

## 3. How it actually works

**All tests run in one VM, concurrently.** `pooka test` starts one VM and runs
the tests in a pool as wide as the number of schedulers, each test in its own
process. A test passes if its process finishes and fails if it crashes. So
tests share everything global: registered names, ports, files, environment
variables, persistent terms, and anything else that is not inside the test's
process.

**There is no timeout per test.** A test that waits forever (a request to a
deadlocked actor, a `receive_forever`) holds up the run. Waits in tests should
have limits.

**Output is captured per test.** What a test prints is shown with its result;
the default logger handler is removed while tests run.

**Properties are repeatable.** `poke` uses an explicit seed, so a property run
fails the same way every time, and a failure reports the smallest input it
could shrink to and the seed to replay it.

## 4. Plausible but wrong

The code is in `examples/ch14_testing`; each item is a test in
`test/testing.spec.pooka`.

### 4.1 Example tests that share the code's blind spot

```pooka
take_wrong(letters: List(String), size: Int, acc: List(String)) -> List(String) {
  match list.length(letters) >= size {
    True -> take_wrong(list.drop(letters, size), size, [string.join(list.take(letters, size), ""), ..acc])
    False -> list.reverse(acc)
  }
}
```

A chunking function that forgets the last, shorter chunk. The example test,
`"owlsfox!"` in chunks of 4, divides evenly and passes. A property ("joining
the chunks gives back the text") over generated strings and sizes fails at
once. Fix: state what must hold for every input and test that, besides a few
examples.

### 4.2 Sleeping instead of waiting

```pooka
testing.slow_double(21, 50, reply)
otp.sleep(10)
should.equal(otp.receive(reply, 0), None)    // the answer is not there yet
```

A test that sleeps a guessed amount and then looks without waiting passes on
a fast machine and fails on a loaded CI runner (here the work takes 50 ms and
the sleep is 10). Fix: wait for the thing itself with a generous limit
(`otp.receive(reply, 1000)`), so a fast machine finishes early and a slow one
still passes.

### 4.3 A generator too narrow to reach the bug

```pooka
property.check(generator.integers(0, 200), testing.byte_ok, property.defaults())       // Ok
property.check(generator.integers(-1000, 1000), testing.byte_ok, property.defaults())  // Error
```

The function clamps values above 255 but not below 0. A property over 0 to
200 passes forever. Fix: generators that cover the whole domain the code
accepts, including negative numbers, empty and very long strings, and
non-ASCII text.

### 4.4 A fixed name shared between tests

```pooka
supervisor.start(supervisor.spec(Strategy.OneForOne, []).with_name("book-shared"))
```

A registered name is global to the VM. Two tests that use the same name (or
one test run while another still holds it) fail to start, and because tests
run concurrently, which one fails changes from run to run. Fix: unique names
per test, port 0 for servers (and read the real port back), temporary
directories per test.

## 5. Review checklist and sources

- ☐ Each module under test has at least one property over the whole input
  domain, not only examples
- ☐ Tests wait for events with limits; no test depends on a sleep being long
  enough
- ☐ Generators include edges: negatives, zero, empty, very long, non-ASCII,
  split input
- ☐ No two tests use the same name, port, file or environment variable
- ☐ Every wait in a test has a limit, so a deadlock fails instead of hanging
- ☐ Tests exercise failure paths: crashes, timeouts, invalid input

### Sources

- Pooka, Testing: <https://pooka.run/docs/testing/>
- Pooka cookbook, test with poke; table-driven tests: <https://pooka.run/cookbook/test-with-poke/>, <https://pooka.run/cookbook/table-driven-tests/>
- `poke`: <https://hexdocs.pm/poke/>
- Pooka test runner (`run_tests`, `test_pool`): <https://github.com/pooka-lang/pooka/blob/main/src/compiler/codegen/pooka_runtime_ffi.erl>
