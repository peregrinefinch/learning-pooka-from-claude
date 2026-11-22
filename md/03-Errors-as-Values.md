---
title: "Errors as Values — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 3 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why errors are values

In Pooka, a function that can fail says so in its type: it returns
`Result(value, error)`. The caller has to look inside to get the value, so a
failure cannot go by unnoticed the way an unchecked exception or a forgotten
return code can. The compiler adds a check of its own: a `Result` that is
dropped on the floor is a warning.

Crashes still exist, and on the BEAM they are useful: a process that fails is
restarted by its supervisor (chapter 8). The skill is choosing which to use. A
`Result` is for failures the caller can do something about. A crash is for
"this cannot happen" and for failures nobody nearby can repair.

## 2. The building blocks

| Tool | Use it for | What happens |
| --- | --- | --- |
| `Result(a, e)` | An operation that can fail | `Ok(a)` or `Error(e)` |
| `?` | Passing an error up | `Error` returns from the function at once |
| `match` | Deciding what an error means | Any handling you like |
| `result.map_error` | Adding context to an error | A new error value |
| `list.try_map`, `list.try_fold` | All or nothing over a list | The first `Error` wins |
| `Option(a)` | Something absent, with no reason needed | `Some(a)` or `None` |
| `let assert` | A pattern that must match | A crash if it does not |
| `assert` | A condition that must hold | A crash if it does not |
| `panic as "..."` | A state that must never happen | A crash, always |
| `todo as "..."` | Unfinished code | A crash when reached, and a compile warning |
| `let _ = value` | Discarding on purpose | Nothing; silences the warning |

`?` works only on a `Result`, inside a function returning a compatible
`Result`; `option.to_result` turns an `Option` into one first. It binds
tighter than `|>`, so a pipeline needs parentheses:

```pooka
let x = (int.parse(a) |> result.map_error(fn(_) { "x is not a number" }))?
```

## 3. How it actually works

**A `Result` is a tagged tuple.** `Ok(v)` is `{ok, V}` and `Error(e)` is
`{error, E}` on the BEAM, the same shapes Erlang and Gleam use, which is why
they cross between languages unchanged.

**`?` is an early return.** On `Error(e)` the function returns `Error(e)`
immediately; nothing after it runs. The error is passed on as it is: it does
not record where it came from. Context is whatever you put into the error
value.

**The compiler warns about dropped Results, and only about Results.** An
expression statement whose value is a `Result` produces "discarded Result".
`let _ = ...` tells the compiler the discard is deliberate, and from then on
nobody is told anything. Dropping any other value is silent (chapter 4).

**Crashes are exits of the current process.** `let assert`, `assert`, `panic`
and `todo` raise an error with a message and a source location. The process
ends; whoever is linked to it or monitors it hears about it (chapters 7 and
8). They are always active: there is no release mode that removes them.

## 4. Plausible but wrong

The code is in `examples/ch03_errors`; each item is a test in
`test/errors.spec.pooka`.

### 4.1 `let _ =` to quiet the warning

```pooka
loop_wrong(sink: Sink, written: Int, count: Int) -> Int {
  match written == count {
    True -> written
    False -> {
      let _ = sink.write(written)
      loop_wrong(sink, written + 1, count)
    }
  }
}
```

The compiler warned about the discarded `Result`, and `let _ =` made the
warning go away. The sink closed after three writes (a client that left), and
the loop writes to nobody another 997 times. In a streaming response that is a
producer working until its timeout for a connection that is gone. Fix: `?`,
so the first error ends the loop and is returned.

### 4.2 `?` without context

```pooka
let x = (int.parse(a) |> result.map_error(fn(_) { "not a number" }))?
let y = (int.parse(b) |> result.map_error(fn(_) { "not a number" }))?
```

Both steps fail with the same message, so the error says something went wrong
but not where, or with which input. Fix: say which step failed and include the
value that failed it (`"x is not a number: " + a`).

### 4.3 `Option` where the caller needs a reason

```pooka
lookup_wrong(table: List(#(String, Int)), key: String) -> Option(Int) {
  list.key_find(table, key)
}
```

`None` cannot say whether the key was missing or the value was invalid, and
here a negative value is passed on as if it were fine. Fix: a `Result` with an
error that says what was wrong; keep `Option` for absence that needs no
explanation.

### 4.4 `todo` behind a wildcard

```pooka
discount_wrong(code: String) -> Int {
  match code {
    "WELCOME" -> 10
    _ -> todo as "other codes"
  }
}
```

The compiler warns, the warning scrolls past, and every test uses
"WELCOME". The first customer with another code crashes the request. Fix:
finish it, or return an error for unknown codes; treat `todo found` as a
release blocker (a CI step can fail on it).

### 4.5 `filter_map` over input that must all be valid

```pooka
parse_all_wrong(texts: List(String)) -> List(Int) {
  list.filter_map(texts, fn(text: String) { result.to_option(int.parse(text)) })
}
```

`["1", "2", "three", "4"]` becomes `[1, 2, 4]`: the bad value disappears and
the total is wrong without an error anywhere. Fix: `list.try_map`, which stops
at the first error and returns it; use `filter_map` only when skipping is
really what you want.

## 5. Review checklist and sources

- ☐ Every `let _ =` on a `Result` has a reason a reviewer would accept;
  failures that mean "stop" use `?` or `match`
- ☐ Errors passed up with `?` carry the step and the input that failed
- ☐ `Option` is used for absence, `Result` for failure
- ☐ No `todo` remains in code that ships; `todo found` warnings fail CI
- ☐ All-or-nothing input is parsed with `try_map`/`try_fold`, not
  `filter_map`
- ☐ `let assert`, `assert` and `panic` guard invariants, not input

### Sources

- Tour of Pooka, chapter 7 (`?`, `let assert`, `assert`, `panic`, `todo`): <https://pooka.run/tour/>
- `pooka/result`, `pooka/option`, `pooka/list`: <https://hexdocs.pm/pooka_stdlib/>
- Erlang, Errors and Error Handling: <https://www.erlang.org/doc/system/errors.html>
- Erlang, Processes (exits and links): <https://www.erlang.org/doc/system/ref_man_processes.html>
