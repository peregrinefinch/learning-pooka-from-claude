---
title: "Bit Arrays and Binaries — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 11 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why bit arrays matter

Everything that crosses a boundary is bytes: a request on a socket, a file, a
sensor reading on a serial line, a frame on a bus. Pooka's `BitArray` is the
BEAM's binary, with the BEAM's bit syntax for reading and writing it: patterns
that take a structure apart in one step, and constructors that build one.

Two things make them easy to misuse. The syntax has defaults (units, sign,
byte order) that are right for some formats and wrong for others. And the
memory model is not what it looks like: a small slice can keep a large binary
alive, and some ways of building a binary copy everything every time.

## 2. The building blocks

| Segment | Means |
| --- | --- |
| `n` or `n:8` | An unsigned 8-bit integer |
| `n:16` | An unsigned 16-bit big-endian integer |
| `n:16-signed`, `n:16-little`, `n:size(16)-signed-big` | Signedness and byte order |
| `body:bytes-size(n)` | `n` bytes |
| `body:bits-size(n)` | `n` bits |
| `rest:bytes` | The remaining bytes (a whole number of them) |
| `rest:bits` | The remaining bits |
| `"GET ":utf8` | Those UTF-8 bytes |

```pooka
read_letter(bytes: BitArray) -> Result(String, String) {
  match bytes {
    <<1:8, length:16, body:bytes-size(length), _:bits>> ->
      match bit_array.to_string(body) {
        Ok(text) -> Ok(text)
        Error(_) -> Error("the letter is not text")
      }
    _ -> Error("the envelope is damaged")
  }
}
```

`pooka/bit_array`: `byte_size`, `bit_size`, `append`, `concat`, `slice`,
`to_string`, `from_string`.

## 3. How it actually works

**Large binaries are shared, small ones copied.** A binary over 64 bytes lives
outside process heaps, reference-counted, and is shared when sent in a message
or kept in a data structure. Binaries of 64 bytes or less live on the heap and
are copied.

**A slice is a view.** Matching `header:bytes-size(256)` out of a 1 MiB packet
makes a sub-binary: a small object pointing into the packet. As long as the
slice is alive, the whole packet is too. Very small slices are copied out by
the VM instead (a 16-byte id taken from the same packet referenced 16 bytes
in the examples), so the problem shows with the medium-sized pieces programs
keep: headers, names, keys, tokens.

**`concat` of one piece is that piece.** `bit_array.concat([piece])` returns
`piece` unchanged, view and all; it does not copy. `binary:copy/1` does.

**Appending is cheap, prepending is not.** The VM can grow a binary in place
when a loop keeps appending to the end of the one it built last. Putting each
new piece in front copies everything built so far, every time: quadratic.
Collecting pieces in a list and joining once with `concat` copies each byte
once.

**Sizes count bits unless a unit says otherwise.** `n:16` reads 16 bits;
`body:bits-size(n)` reads `n` bits; `body:bytes-size(n)` reads `n` bytes.
Integers are unsigned and big-endian unless the segment says `signed` or
`little`.

## 4. Plausible but wrong

The code is in `examples/ch11_bits`; each item is a test in
`test/bits.spec.pooka`.

### 4.1 Keeping a slice of something large

```pooka
header_wrong(packet: BitArray) -> BitArray {
  let assert <<header:bytes-size(256), _:bytes>> = packet
  header
}
```

The header is 256 bytes, and it keeps the whole 1 MiB packet in memory: the
test measures 1,048,576 referenced bytes. Keep a few of these in a cache or a
long-lived process and memory grows by the size of what they came from. The
obvious fix is also wrong: `bit_array.concat([header])` returns the same view.
Fix: copy what you keep beyond the current request, with `binary:copy`:

```pooka
external Binaries from erlang "binary" {
  copy(bytes: BitArray) -> BitArray
}
```

### 4.2 A size in bits where bytes were meant

```pooka
body_wrong(frame: BitArray) -> BitArray {
  let assert <<length:16, body:bits-size(length), _:bits>> = frame
  body
}
```

The length field says 3, meaning three bytes; `bits-size` reads three bits,
and the pattern still matches because `_:bits` takes the rest. Tests that
only check the match succeeded pass. Fix: `bytes-size(length)`, and test the
contents.

### 4.3 Signed or little-endian data read with the defaults

```pooka
temperature_wrong(reading: BitArray) -> Int {
  let assert <<tenths:16>> = reading
  tenths
}
```

A sensor sends -5.0 °C as a signed little-endian 16-bit count of tenths
(`0xce 0xff`). Read with the defaults it is 52,991. Room temperatures in tests
are positive and happen to work if the test data was written big-endian.
Fix: say what the format says: `tenths:16-signed-little`.

### 4.4 Building a binary by prepending

```pooka
join_wrong(pieces: List(BitArray)) -> BitArray {
  list.fold(pieces, <<>>, fn(acc: BitArray, piece: BitArray) { <<piece:bits, acc:bits>> })
}
```

Each step copies everything built so far. With 4,000 pieces of 100 bytes it is
more than ten times slower than joining once in the test, and the gap grows
with the square of the size. Fix: collect the pieces (in reverse if that is
easier) and `bit_array.concat` them once, or append to the end.

## 5. Review checklist and sources

- ☐ Slices kept beyond the current request (in caches, state, messages to
  long-lived processes) are copied with `binary:copy`
- ☐ Every `-size(n)` says `bytes` or `bits`, and the test checks the
  contents, not only the match
- ☐ Signedness and byte order are written out for every integer field of an
  external format
- ☐ Binaries are built by appending or by one `concat`, never by prepending
  in a loop
- ☐ Bytes from outside are converted to strings with `to_string` and its
  error handled (chapter 1)

### Sources

- Tour of Pooka, chapter 4 (bit arrays): <https://pooka.run/tour/>
- `pooka/bit_array`: <https://hexdocs.pm/pooka_stdlib/>
- Erlang, Constructing and Matching Binaries (sub-binaries, appending): <https://www.erlang.org/doc/system/binaryhandling.html>
- Erlang, Bit Syntax: <https://www.erlang.org/doc/system/bit_syntax.html>
- Erlang, `binary:copy/1`, `binary:referenced_byte_size/1`: <https://www.erlang.org/doc/apps/stdlib/binary.html>
