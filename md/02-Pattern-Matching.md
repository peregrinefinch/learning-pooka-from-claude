---
title: "Pattern Matching — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 2 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why matching is the main control structure

Pooka has no `if` statement. Every decision is a `match`: a value, and a list
of shapes it might have, each with what to do. A match is both a test and a
destructuring: when a shape fits, the names in it are bound to the parts.

The compiler checks that a match covers every case of the types it can see
whole: `Bool`, `Option`, `Result`, enums and class families. That catches the
forgotten case at compile time. What it cannot check is your intent: which
arm a value should reach when several fit, and whether input will ever have
the shape you wrote down.

## 2. The building blocks

| Pattern | Matches | Binds |
| --- | --- | --- |
| `42`, `"owl"`, `True` | That exact value | Nothing |
| `name` | Anything | The whole value |
| `_` | Anything | Nothing |
| `#(a, b)` | A two-element tuple | Its parts |
| `[]`, `[x]` | An empty list, a list of exactly one | The element |
| `[x, ..rest]`, `[x, ..]` | A list of at least one | The head (and the rest) |
| `Some(x)`, `Ok(v)` | That variant | Its contents |
| `Circle(r)` | That class, every field in order | The fields |
| `<<n, body:bytes-size(n), rest:bytes>>` | Bytes of that layout | The parts (chapter 11) |
| `a \| b` | Either pattern | The names both bind |

An arm can add a guard: `Fox(_, tails) if tails > 8 -> "an old fox"`.

`let` binds with a pattern that cannot fail (`let #(a, b) = pair`).
`let assert` binds with one that can, and crashes the process when it does
not match.

## 3. How it actually works

**Arms are tried in order, and the first that fits wins.** A match compiles to
an Erlang `case`: the VM tries each arm's pattern, then its guard, top to
bottom. A later arm is never consulted once an earlier one has matched.

**Exhaustiveness covers shapes, not guards.** The compiler knows every member
of a class family (they must live in one module, chapter 5), every enum
variant, and the variants of `Option` and `Result`. It does not reason about
guards: two arms guarded by `tails > 1` and `tails > 8` look like two
different arms to it, even though the second can never run after the first.

**Literal patterns compare exactly.** `"content-type"` matches that string and
nothing else: not `"Content-Type"`, not `"content-type "`, and not a value
with parameters after it.

**Bit-array patterns read a prefix.** `<<n, body:bytes-size(n), rest:bytes>>`
needs at least `1 + n` bytes. With fewer, the pattern does not match. It does
not say "wait for more"; that is for the program to decide.

**`let assert` is a crash, not a check.** On a mismatch it raises in the
current process. In a supervised worker that is a restart; in a handler it is
a failed request; in a test it is a failed test. It is the right tool for
"this cannot happen", and the wrong one for "this input might be odd".

## 4. Plausible but wrong

The code is in `examples/ch02_matching`; each item is a test in
`test/matching.spec.pooka`.

### 4.1 A wider guard before a narrower one

```pooka
describe_wrong(fox: Fox) -> String {
  match fox {
    Fox(_, tails) if tails > 1 -> "a fox with tails"
    Fox(_, tails) if tails > 8 -> "an old fox"
    Fox(_, _) -> "a young fox"
  }
}
```

Every fox with more than one tail stops at the first arm; "an old fox" is
never returned, and the compiler cannot tell, because it does not compare
guards. Fix: order arms from the narrowest condition to the widest, and test
a value for each arm.

### 4.2 Treating half a message as a bad message

```pooka
parse_wrong(bytes: BitArray) -> Parsed {
  match bytes {
    <<size, payload:bytes-size(size), rest:bytes>> -> Frame(payload, rest)
    _ -> Invalid("bad frame")
  }
}
```

Every test passes a whole frame. A real socket delivers a frame in two reads
as often as in one, and the first half is rejected as invalid. Fix: tell
"not enough yet" apart from "wrong": a `NeedMore` result when the length byte
promises more than has arrived, `Invalid` only for bytes that can never
become valid.

### 4.3 `[x]` for "at least one"

```pooka
first_name_wrong(names: List(String)) -> String {
  match names {
    [name] -> name
    _ -> "nobody"
  }
}
```

`[name]` matches a list of exactly one element. With two names, the answer is
"nobody". Fix: `[name, ..]` for "starts with", and `[]` for the empty case, so
the compiler checks the rest.

### 4.4 `let assert` on input

```pooka
port_wrong(pair: List(String)) -> String {
  let assert [_, port] = pair
  port
}
```

`"localhost:8080"` splits into two parts; `"[::1]:8080"` splits into four, and
the process crashes. Fix: `match`, and return a `Result` the caller can turn
into an error message.

### 4.5 Literal patterns on names that have case

```pooka
match header {
  #("content-type", "application/json") -> True
  _ -> False
}
```

HTTP header names are case-insensitive and values may carry parameters, so
`Content-Type` and `application/json; charset=utf-8` both fail to match.
Fix: normalise before matching (`string.lowercase` on the name, split the
value at `;`), or match a normalised type you parsed once.

## 5. Review checklist and sources

- ☐ Guarded arms are ordered from the narrowest condition to the widest, and
  each arm has a test that reaches it
- ☐ Parsers of streamed input distinguish "incomplete" from "invalid"
- ☐ `[x]` is meant as "exactly one"; "at least one" is `[x, ..]`
- ☐ `let assert` appears only where a mismatch is a bug, never on input
- ☐ Literal patterns are matched against normalised values where case or
  parameters can vary

### Sources

- Tour of Pooka, chapter 3 (match, guards, alternatives, lists): <https://pooka.run/tour/>
- Tour of Pooka, chapter 4 (bit arrays): <https://pooka.run/tour/>
- Erlang, Pattern Matching and case expressions: <https://www.erlang.org/doc/system/expressions.html>
- Erlang, Constructing and Matching Binaries: <https://www.erlang.org/doc/system/binaryhandling.html>
- RFC 9110 section 5.1, field names are case-insensitive: <https://www.rfc-editor.org/rfc/rfc9110#section-5.1>
