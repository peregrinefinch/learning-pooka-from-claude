---
title: "Talking to Erlang — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 13 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why interop is a trust boundary

Pooka shares the BEAM with Erlang, Elixir and Gleam, and can call any of them
directly. That is a huge library for free: OTP's crypto, ssl, file and network
code, and every Hex package. The price is one sentence in the interop guide:
Pooka trusts the types you write. An `external` declaration is a promise the
compiler cannot check. When the promise is wrong, the program compiles, the
happy path works, and the failure appears later, somewhere else.

## 2. The building blocks

```pooka
external Lists from erlang "lists" {
  reverse(items: List(a)) -> List(a)
}
```

The languages are `erlang`, `elixir`, `gleam` and `lfe`. Your own foreign
code goes in `ffi/` (and test-only helpers in `test/ffi/`).

| Pooka | On the BEAM |
| --- | --- |
| `Int`, `Float` | integer, float |
| `String` | UTF-8 binary |
| `BitArray` | binary or bitstring |
| `Bool` | `true`, `false` |
| `Nil` | `nil` |
| `List(a)` | list |
| `#(a, b)` | tuple `{A, B}` |
| `Ok(v)`, `Error(e)` | `{ok, V}`, `{error, E}` |
| `Some(v)`, `None` | `{some, V}`, `none` |
| `Parcel.Packed` | the atom `'Parcel.Packed'` |
| Objects and actors | Opaque: use constructors and methods |

From Erlang, a module `shapes` in package `shapes` is
`'pooka@shapes@shapes'`; `Point(1, 2)` is `'$class@Point@new'(1, 2)` and a
method takes the object first.

## 3. How it actually works

**There is no check at the boundary.** The compiler takes the declared
signature as true and generates a plain remote call. Whatever the Erlang
function returns flows into Pooka code typed as the declaration says. A
mismatch surfaces where the value is first used as that type: a string
concatenation, a pattern match, a call into another library.

**Erlang's conventions are not Pooka's.** Much of OTP returns atoms for errors
(`{error, enoent}`), `false` or `undefined` for absence, and charlists (lists
of code points) for text, where Pooka expects binaries, `none` and `{some, V}`.
A signature written from Pooka's point of view is often subtly wrong for the
function it describes.

**A wrapper makes the promise true.** A few lines of Erlang in `ffi/` can
convert reasons to binaries, `false` to `none`, and charlists to binaries, so
the Pooka signature describes what really comes back. The standard library
does this for most of OTP already (`pooka/env`, `pooka/file`, `pooka/io`).

**FFI module names are global.** Every `.erl` file becomes a module in one
namespace shared by the whole VM. Prefix yours with the package name.

## 4. Plausible but wrong

The code is in `examples/ch13_interop`; each item is a test in
`test/interop.spec.pooka`.

### 4.1 An atom where the signature says String

```pooka
external Erlang from erlang "file" {
  read_file(path: String) -> Result(BitArray, String)
}

describe_wrong(path: String) -> String {
  match Erlang.read_file(path) {
    Ok(_) -> "read " + path
    Error(reason) -> "cannot read " + path + ": " + reason
  }
}
```

Reading an existing file works. For a missing one, `file:read_file` returns
`{error, enoent}`: an atom, which the code treats as a String, and the
concatenation crashes. Fix: a wrapper in `ffi/` that converts the reason with
`atom_to_binary`, or the standard library's `pooka/file`.

### 4.2 `false` and bare tuples as an Option

```pooka
external Lists from erlang "lists" {
  keyfind(key: String, position: Int, pairs: List(#(String, Int))) -> Option(#(String, Int))
}
```

`lists:keyfind` returns the tuple itself or `false`, never `{some, ...}` or
`none`, so both the found and the missing case fail to match. Fix: a wrapper
returning `{some, Tuple}` or `none`, or a Pooka function (`list.key_find`).

### 4.3 A binary where Erlang wants a charlist

```pooka
external Os from erlang "os" {
  getenv(name: String) -> String
}
```

`os:getenv` takes and returns charlists (and `false` when unset). Passing a
Pooka String raises `badarg`. Fix: the standard library's `env.get`, which
returns `Result(Option(String), EnvError)`; for other charlist APIs, a wrapper
that converts with `unicode:characters_to_list` and back.

## 5. Review checklist and sources

- ☐ Every `external` signature was checked against the foreign function's
  documented return values, including the error and absent cases
- ☐ Atoms, `false`, `undefined` and charlists are converted in a wrapper, not
  trusted into `String` or `Option`
- ☐ The standard library is used where it already wraps OTP
- ☐ FFI module names carry the package's prefix
- ☐ Each external has a test that exercises its failure path, not only its
  success
- ☐ Erlang code calling Pooka uses constructors and methods, never tuple
  layouts

### Sources

- Pooka, BEAM interop: <https://pooka.run/docs/interop/>
- Pooka cookbook, call Erlang: <https://pooka.run/cookbook/call-erlang/>
- Pooka cookbook, use Elixir or Gleam: <https://pooka.run/cookbook/use-elixir-or-gleam/>
- Erlang, `file:read_file/1`: <https://www.erlang.org/doc/apps/kernel/file.html#read_file/1>
- Erlang, `lists:keyfind/3`: <https://www.erlang.org/doc/apps/stdlib/lists.html#keyfind/3>
- Erlang, `os:getenv/1`: <https://www.erlang.org/doc/apps/kernel/os.html#getenv/1>
