---
title: "Values and Types — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 1 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why values come first

A Pooka program is made of values that never change. An `Int` stays the number
it is, a `String` stays the text it is, and every operation that seems to
change something returns a new value instead. Types are checked before the
program runs, so an `Int` is never quietly treated as a `Float` or a
`String`.

That rules out a whole class of bugs, but not the ones that live inside a
type: a number that is the right type and the wrong size, a string measured
in the wrong unit, a float that is almost equal. Those compile, pass the
first test, and wait.

## 2. The building blocks

| Type | What it is | Notes |
| --- | --- | --- |
| `Int` | A whole number of any size | No overflow and no wraparound |
| `Float` | A 64-bit IEEE double | `0.1 + 0.2 != 0.3` |
| `String` | UTF-8 text | Always valid UTF-8 |
| `BitArray` | Raw bytes (or bits) | Chapter 11 |
| `Bool` | `True` or `False` | |
| `Nil` | The value of nothing in particular | What a function returns when it only acts |
| `List(a)` | A linked list | Chapter 12 |
| `#(a, b)` | A tuple | |
| `Option(a)` | `Some(a)` or `None` | Something may be absent |
| `Result(a, e)` | `Ok(a)` or `Error(e)` | Something may fail (chapter 3) |
| `fn(a) -> b` | A function | |

### Numbers are two kinds, kept apart

`+`, `-` and `*` work on two Ints or two Floats, never one of each:
`int.to_float` converts. `/` is for Floats only. Integer division is
`int.divide(a, b)`, which returns a `Result` because the divisor may be zero,
and `int.remainder` or `%` gives the remainder.

```pooka
let assert Ok(q) = int.divide(-5, 2)   // -2: truncated toward zero
let r = -7 % 3                         // -1: the sign of the dividend
```

### Text has three lengths

| Function | Counts | `"naïve"` | `"🇬🇷"` |
| --- | --- | --- | --- |
| `string.byte_size` | UTF-8 bytes | 6 | 8 |
| `string.length` | Unicode code points | 5 | 2 |
| `string.grapheme_length` | What a reader sees as one character | 5 | 1 |

### Bytes become text only when checked

`bit_array.to_string(bytes)` returns `Result(String, Nil)`: bytes from a file
or a socket are a `String` only if they are valid UTF-8.

## 3. How it actually works

**Integers are bignums.** The VM stores small integers in a machine word and
grows them into heap objects as needed, without limit. Nothing overflows, so
nothing warns you either: a size read from input can be any number of digits
long, and arithmetic on it simply gets slower and larger.

**Integer division truncates toward zero.** `int.divide(-1, 1000)` is `Ok(0)`,
the same as `int.divide(1, 1000)`. Floor division (rounding down) is what
bucketing, pagination and time windows usually need, and it differs for every
negative input.

**Floats are binary fractions.** `0.1` has no exact binary representation, so
sums of decimals rarely compare equal to the decimal you expect. Money and
counts belong in `Int` (cents, tenths); measurements compare within a
tolerance.

**Strings are UTF-8 binaries.** A Pooka `String` is the same thing as an
Erlang binary holding UTF-8, which is why it crosses to Erlang and Elixir
unchanged (chapter 13). Byte size is what goes on the wire; code points are
what `string.length` counts; graphemes are what a person counts.

## 4. Plausible but wrong

The code is in `examples/ch01_values`; each item is a test in
`test/values.spec.pooka`.

### 4.1 Bucketing with truncating division

```pooka
bucket_wrong(millis: Int, width: Int) -> Int {
  let assert Ok(q) = int.divide(millis, width)
  q
}
```

`bucket_wrong(1, 1000)` and `bucket_wrong(-1, 1000)` are both `0`. Every
negative timestamp, offset or coordinate lands one bucket too high, and the
bucket around zero is twice as wide. Tests with positive numbers pass. Fix:
floor division, written once: subtract one from the quotient when the
remainder is negative.

### 4.2 A Content-Length from the string's length

```pooka
content_length_wrong(text: String) -> Int {
  string.length(text)
}
```

Right for ASCII, wrong for "naïve" (5 code points, 6 bytes). A peer reading
exactly that many bytes stops one byte early and the next message starts
mid-character. Fix: `string.byte_size(text)` for anything that measures bytes:
headers, buffers, limits, offsets. Use `grapheme_length` only for what people
read, such as truncating a display name.

### 4.3 Comparing sums of floats with `==`

```pooka
balanced_wrong(parts: List(Float), total: Float) -> Bool {
  sum(parts, 0.0) == total
}
```

`[0.5, 0.25]` sums to `0.75` exactly, so the first test passes;
`[0.1, 0.2]` does not sum to `0.3`. Fix: count money in integer cents, or
compare within a tolerance (`float.abs(a - b) < 0.000001`).

### 4.4 Trusting a number because it parsed

```pooka
allocate_wrong(declared: String) -> Result(Int, String) {
  match int.parse(declared) {
    Ok(n) -> Ok(n)
    Error(_) -> Error("not a number")
  }
}
```

`int.parse("99999999999999999999999999")` succeeds: Pooka has no maximum
integer. A size, a count or a timeout from outside should be bounded where it
enters, not where it is used. Fix: check the range in the same match (`Ok(n)
if n >= 0 && n <= limit`).

### 4.5 Forcing bytes into a String

```pooka
describe_wrong(bytes: BitArray) -> String {
  let assert Ok(text) = bit_array.to_string(bytes)
  text
}
```

Works for every test written with string literals; crashes on the first file
or packet that is Latin-1, binary, or cut in the middle of a character. Fix:
match the `Result` and decide what invalid input means (an error, a
replacement character, or keeping the bytes).

## 5. Review checklist and sources

- ☐ Integer division of possibly negative values uses floor division where
  buckets, pages or windows are meant
- ☐ Every byte count (lengths, offsets, limits) uses `byte_size`, not `length`
- ☐ No `==` on computed Floats; money and counts are Ints
- ☐ Numbers from input are range-checked where they are parsed
- ☐ Bytes from outside are converted with `bit_array.to_string` and the error
  case is handled

### Sources

- Tour of Pooka, chapters 1 and 4: <https://pooka.run/tour/>
- `pooka/int`, `pooka/float`, `pooka/string`, `pooka/bit_array`: <https://hexdocs.pm/pooka_stdlib/>
- Erlang, Numbers (arbitrary-size integers): <https://www.erlang.org/doc/system/data_types.html>
- Erlang, Using Unicode: <https://www.erlang.org/doc/apps/stdlib/unicode_usage.html>
- What every computer scientist should know about floating-point arithmetic: <https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html>
