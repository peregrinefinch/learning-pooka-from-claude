---
title: "Families, Interfaces and Enums — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 5 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why there are three ways to say "one of several"

Pooka has three ways to describe a value that can be one of several kinds,
and each makes a different promise:

- A **class family** (`class Circle(r: Float) is Shape`) is closed: every
  member lives in the parent's module, so the compiler knows them all and can
  check that a `match` covers them.
- An **interface** (`interface Sensor { ... }`, kept with `with`) is open: any
  class or actor, in any package, can keep the promise. Nobody can list the
  members.
- An **enum** (`enum Parcel { Packed, Shipped, Delivered }`) is a closed set of
  names without data.

Choosing well is half the battle: a family when you want the compiler to
check every case, an interface when others must be able to add their own, an
enum instead of strings for states. The other half is not throwing away what
you chose, usually with one `_ ->` arm.

## 2. The building blocks

```pooka
class Shape {}
class Circle(r: Float) is Shape
class Rect(w: Float, h: Float) is Shape

interface Sensor {
  name() -> String
  celsius() -> Float
}

class Thermometer(label: String, reading: Float) with Sensor {
  name() -> String { label }
  celsius() -> Float { reading }
}

enum Parcel {
  Packed,
  Shipped,
  Delivered
}
```

| | Class family | Interface | Enum |
| --- | --- | --- | --- |
| Members declared | In the parent's module only | Anywhere, with `with` | In the enum |
| Carries data | Yes, fields per member | Yes, whatever the class has | No |
| `match` checked for every case | Yes | No (needs `_`) | Yes |
| Shared behaviour | Methods on the parent | Functions taking the interface | Functions |
| Default method bodies | Yes (a parent method) | No: interface methods have no bodies | — |

An interface can be generic (`interface Reader(a) { read() -> a }`); a class
can keep several (`with Glowing, Switchable`) and extend a parent at the same
time (`is Creature with Glowing`). Actors keep interfaces too (chapter 6).

## 3. How it actually works

**Families are checked because they are closed.** A subclass must be declared
in the parent's module; another module that tries gets "class inheritance
crosses a module boundary". In return, a `match` on the parent that misses a
member is a compile error, until someone writes `_ ->`, after which every new
member silently takes that arm.

**Interfaces dispatch at run time.** Calling `sensor.celsius()` on an interface
value looks up the method for the value's actual class when it runs. A
`match` on an interface value against a concrete class compiles, but needs a
`_` arm, because the set of classes is open.

**Enums are atoms.** `Parcel.Packed` is the atom `'Parcel.Packed'` on the BEAM:
cheap to compare, impossible to misspell in Pooka (a typo does not compile),
and readable from Erlang.

**Expected types do not always reach a list literal (0.3.3).** A list literal
is typed by its first element, so `[Thermometer(...), Fahrenheit(...)]`
annotated as `List(Sensor)` fails to compile in Pooka 0.3.3. Bind each element
as the interface first. Fixed on main after 0.3.3 (pooka#60). Class families
are not affected.

## 4. Plausible but wrong

The code is in `examples/ch05_families`; each item is a test in
`test/families.spec.pooka`.

### 4.1 A wildcard arm on a family

```pooka
area_wrong(shape: Shape) -> Float {
  match shape {
    Circle(r) -> 3.14159 * r * r
    Rect(w, h) -> w * h
    _ -> 0.0
  }
}
```

Written when there were two shapes, so the `_` covered nothing. Then
`Triangle` joined the family, the compiler stayed quiet, and every triangle
has an area of zero. The same happens when code matches an interface value
against the classes it knows: every new implementer lands in `_`. Fix: name
every member and leave out `_` on families, so the compiler points at every
match that needs the new case. On interfaces, call a method instead of
matching on the class.

### 4.2 Strings for states

```pooka
deliver_wrong(state: String) -> String {
  match state {
    "packed" -> "shipped"
    "shipped" -> "delivered"
    _ -> state
  }
}
```

`"Packed"`, `"pakced"` and `"delivered "` are all valid states as far as the
compiler knows; they fall through `_` and the parcel never moves. Fix: an
enum, which makes a typo a compile error and lets the match be checked for
every state. Convert to and from strings once, at the edge.

### 4.3 Copying behaviour into each implementer

Interfaces cannot carry default bodies, so a "warmest sensor" or "average
reading" written into each class drifts apart as the classes change. Fix:
write shared behaviour once, as a function taking the interface:

```pooka
warmest(sensors: List(Sensor)) -> String {
  let best = list.fold(sensors, None, fn(found: Option(Sensor), sensor: Sensor) {
    match found {
      Some(other) if other.celsius() >= sensor.celsius() -> found
      _ -> Some(sensor)
    }
  })
  match best {
    Some(sensor) -> sensor.name()
    None -> "none"
  }
}
```

### 4.4 A list of mixed implementers

```pooka
// Rejected by Pooka 0.3.3 (pooka#60).
interface Sensor {
  celsius() -> Float
}

class Thermometer(label: String, reading: Float) with Sensor {
  celsius() -> Float { reading }
}

class Fahrenheit(label: String, reading: Float) with Sensor {
  celsius() -> Float { (reading - 32.0) * 5.0 / 9.0 }
}

house() -> List(Sensor) {
  [Thermometer("study", 21.5), Fahrenheit("porch", 50.0)]
}
```

Correct, and rejected by Pooka 0.3.3: "All elements of a list must have the
same type", because the literal is typed by its first element (pooka#60,
fixed on main). The workaround keeps the intent visible:

```pooka
house() -> List(Sensor) {
  let study: Sensor = Thermometer("study", 21.5)
  let porch: Sensor = Fahrenheit("porch", 50.0)
  [study, porch]
}
```

## 5. Review checklist and sources

- ☐ Matches on class families name every member and have no `_` arm
- ☐ Code does not match interface values against concrete classes; it calls
  their methods
- ☐ States, modes and kinds are enums, converted from strings at the edge
- ☐ Behaviour shared by implementers of an interface lives in one function
  taking the interface
- ☐ Families are used for closed sets you want checked, interfaces for
  extension points

### Sources

- Tour of Pooka, chapter 5 (inheritance, class patterns, interfaces, closed families and open promises): <https://pooka.run/tour/>
- Tour of Pooka, chapter 4 (enums): <https://pooka.run/tour/>
- Pooka interop guide (enum variants as atoms): <https://pooka.run/docs/interop/>
- pooka#60, list literals and interface types: <https://github.com/pooka-lang/pooka/issues/60>
