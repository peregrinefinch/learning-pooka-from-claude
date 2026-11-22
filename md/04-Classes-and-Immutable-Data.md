---
title: "Classes and Immutable Data — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 4 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why classes are values

A Pooka class bundles named fields with the methods that work on them, and,
outside actors (chapter 6), every instance is immutable. A method never
changes its object; it returns a new one. That keeps the familiar
`object.method()` style while giving the guarantees of plain data: an object
can be shared between processes, compared, matched and copied without anyone
else's change surprising you.

The cost is that "changing a field" means building a new object with every
field, and Pooka has no record-update syntax. The mistakes are in those
rebuilds: an argument in the wrong place, a field forgotten, or a new object
built and then thrown away.

## 2. The building blocks

```pooka
class Point(x: Int, y: Int) {
  moved(dx: Int, dy: Int) -> Point {
    Point(x + dx, y + dy)
  }
}

class Lamp {
  let room: String
  let lit: Bool

  new(room: String, lit: Bool) {
    self.room = room
    self.lit = lit
  }

  switched() -> Lamp {
    Lamp(room, !lit)
  }
}
```

| Piece | Meaning |
| --- | --- |
| `class Point(x: Int, y: Int)` | Fields in the header; the constructor takes them in order |
| `let room: String` + `new(...)` | Fields in the body, set by an explicit constructor |
| `self.field = value` | Only inside `new`; methods read fields by name |
| `point.x` | Reading a field |
| `Point(1, 2) == Point(1, 2)` | `True`: equality compares every field |
| `Point(x, y)` in a `match` | A class pattern: every field, in order |

A method cannot return `self`; it builds the result with the constructor (or a
helper), which is what makes every change visible in the code.

## 3. How it actually works

**An object is a tuple with a tag.** The compiler lays a class out as a tuple
of its fields with a tag naming the class. Equality is the VM's structural
equality on that tuple: two objects are equal when every field is equal, and
there is no identity to compare.

**Construction is positional.** `Window(600, 800)` puts the first argument in
the first field. Two fields of the same type can be swapped at any call site,
and the type checker cannot see it.

**There is no record update.** Changing one field of a class with eight fields
means writing all eight. Every such rebuild is a chance to put a field's old
value in, a default in, or a neighbour's value in.

**Nothing warns about a discarded value, except a `Result`.** A statement
whose value is a `Result` produces a warning (chapter 3). A statement whose
value is anything else, including the new object an immutable "update"
returns, is silently thrown away.

## 4. Plausible but wrong

The code is in `examples/ch04_classes`; each item is a test in
`test/classes.spec.pooka`.

### 4.1 Swapped arguments of one type

```pooka
class Window(width: Int, height: Int)

area_text_wrong(height: Int, width: Int) -> Window {
  Window(height, width)
}
```

The caller had height first, the class has width first. It compiles, and a
test with a square window passes. Fix: give meanings their own small types
(`class Width(value: Int)`, `class Height(value: Int)`) so the swap stops
compiling, or build through a function whose parameter names make the order
visible.

### 4.2 A rebuild that forgets a field

```pooka
class Counter(name: String, hits: Int, misses: Int, last: String)

hit_wrong(c: Counter, key: String) -> Counter {
  Counter(c.name, c.hits + 1, 0, key)
}
```

One of many rebuilds puts `0` where `c.misses` belongs, so every hit resets
the misses. Tests that check hits pass. Fix: one helper per field
(`with_hits`, `with_last`), each carrying every other field, and use those
everywhere; then there is one place per field to get right.

### 4.3 Calling an "update" and keeping the old value

```pooka
fill_wrong(basket: Basket, items: List(String)) -> Basket {
  list.each(items, fn(item: String) {
    let _ = basket.add(item)
    Nil
  })
  basket
}
```

Written the way it would be with a mutable object. Each `add` returns a new
basket, which is discarded; the empty basket is returned. Without the `let _`
it would be the same: discarding a value that is not a `Result` gives no
warning. Fix: thread the value through, with `list.fold` or recursion.

### 4.4 Equality that includes fields which are not identity

```pooka
class Query(path: String, asked_at: Int)

same_query_wrong(a: Query, b: Query) -> Bool {
  a == b
}
```

Equality compares every field, including the timestamp, so the same question
asked a second later is a different query: a cache keyed this way never hits.
Fix: compare (or key on) the fields that make up identity, or split the class
into the key and the metadata.

## 5. Review checklist and sources

- ☐ Constructors with several fields of one type are called through named
  helpers, or the fields have distinct types
- ☐ Classes with many fields have one `with_*` helper per field, and rebuilds
  go through them
- ☐ Every call to a method that returns a new object uses the result
- ☐ Values used as keys or compared with `==` contain only identity fields
- ☐ Generated code that "modifies" an object in a loop threads the value
  through, instead of calling methods for their effect

### Sources

- Tour of Pooka, chapter 4 (classes, methods, constructors): <https://pooka.run/tour/>
- Pooka interop guide (how classes look on the BEAM): <https://pooka.run/docs/interop/>
- Erlang, Term comparison: <https://www.erlang.org/doc/system/expressions.html#term-comparisons>
