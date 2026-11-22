---
title: "Collections and Performance — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 12 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why the shape of a collection matters

Most performance problems in generated code are not slow functions; they are
fast functions called in the wrong shape. A Pooka `List` is a linked list:
adding to the front is free, everything that has to reach the end walks the
whole list. Written in a loop, one innocent call turns a linear job into a
quadratic one, and quadratic code passes every test with ten elements.

The fix is almost always to choose the collection by the operation you do
most, and to measure what you changed in a way that survives a busy machine.

## 2. The building blocks

| Operation | `List` | `Dict` | `Set` |
| --- | --- | --- | --- |
| Add | `[x, ..xs]`: O(1) at the front; `list.append`: O(n) at the end | `insert`: O(log n) | `insert`: O(log n) |
| Find by key or value | `list.find`, `list.contains`, `key_find`: O(n) | `get`: O(log n) | `contains`: O(log n) |
| Element at position | `list.at(xs, i)`: O(i) | — | — |
| Size | `list.length`: O(n) | `size`: O(1) | `size`: O(1) |
| Walk everything | `fold`, `map`, `loop x in xs`: O(n) | `fold`, `to_list` | `to_list` |

```pooka
squares(n: Int) -> List(Int) {
  list.reverse(list.fold(list.range(0, n), [], fn(acc: List(Int), i: Int) { [i * i, ..acc] }))
}
```

Text: `string.split` builds a list of new strings; `string.split_once` stops
at the first separator; `pooka/string_tree` and `pooka/bytes_tree` build large
texts and byte sequences from pieces without copying them repeatedly.

## 3. How it actually works

**Lists are cons cells.** `[x, ..xs]` makes one cell pointing at the existing
list, which is shared, not copied. Reaching the end means following every
cell; appending means copying every cell, because the old list cannot change.
`list.length` counts; nothing caches it.

**Maps are the VM's maps.** `Dict` and `Set` are built on Erlang maps: small
ones are sorted arrays, larger ones hash tries, both close to O(log n). In
`pooka_stdlib` 0.4.0, `Dict` reaches its map through closures, which costs
about 1.4 times a direct map call on inserts; stdlib main keeps the map
directly (stdlib#12, fixed by #13, not yet released).

**Tail calls are loops.** A function whose last action is calling itself runs
in constant stack; `list.fold`, recursion with an accumulator and `loop` are
all loops underneath.

**Measuring on a shared machine.** A single timing on a laptop with an editor,
a browser and a build running varies by more than many optimisations are
worth. Compare ratios of the old and new code run side by side, repeat, and
prefer counts that do not depend on the clock: calls per request (`call_time`
tracing), allocations, CPU time per request. The tests in this chapter only
assert ratios of 5 to 20 times, which survive the noise.

## 4. Plausible but wrong

The code is in `examples/ch12_collections`; each item is a test in
`test/collections.spec.pooka`.

### 4.1 Appending in a loop

```pooka
squares_wrong(n: Int) -> List(Int) {
  list.fold(list.range(0, n), [], fn(acc: List(Int), i: Int) { list.append(acc, i * i) })
}
```

It reads like building an array. Each `append` copies the list built so far,
so 10,000 elements cost about 50 million cell copies; the test finds it more
than 20 times slower than prepending and reversing once. Fix: `[x, ..acc]`
and one `list.reverse` at the end, or `list.map` when the shape allows.

### 4.2 Indexing a list in a loop

```pooka
sum_at(values: List(Int), i: Int, n: Int, acc: Int) -> Int {
  match i == n {
    True -> acc
    False -> {
      let assert Some(value) = list.at(values, i)
      sum_at(values, i + 1, n, acc + value)
    }
  }
}
```

An index loop, as in a language with arrays. `list.at(values, i)` walks `i`
cells, so the loop is quadratic. Fix: walk the list (`fold`, a pattern,
`loop`); if random access is really needed, use a `Dict` from index to value
or a tuple of fixed size.

### 4.3 Membership tests against a list

```pooka
unique_wrong(values: List(Int)) -> List(Int) {
  list.reverse(list.fold(values, [], fn(seen: List(Int), value: Int) {
    match list.contains(seen, value) {
      True -> seen
      False -> [value, ..seen]
    }
  }))
}
```

Each `contains` walks everything seen so far. Fix: keep what you have seen in
a `Set` (`set.empty()`, `contains`, `insert`), as `unique` does; or
`list.unique` when order does not matter.

## 5. Review checklist and sources

- ☐ No `list.append`, `list.at`, `list.length` or `list.contains` inside a loop
  over a list of unbounded size
- ☐ Lookups by key use `Dict`; membership uses `Set`
- ☐ Large texts and byte sequences are built with trees or one `concat`
- ☐ Performance claims compare old and new code side by side, repeated, as
  ratios or counts, not one timing
- ☐ Recursion over long inputs is tail recursive or a fold

### Sources

- `pooka/list`, `pooka/dict`, `pooka/set`, `pooka/string_tree`: <https://hexdocs.pm/pooka_stdlib/>
- Erlang, List Handling (Efficiency Guide): <https://www.erlang.org/doc/system/listhandling.html>
- Erlang, Maps (Efficiency Guide): <https://www.erlang.org/doc/system/maps.html>
- Erlang, Profiling (`call_time` tracing, `msacc`): <https://www.erlang.org/doc/system/profiling.html>
- stdlib#12, `Dict` and closures: <https://github.com/pooka-lang/stdlib/issues/12>
