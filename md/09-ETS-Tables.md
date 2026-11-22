---
title: "ETS Tables — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 9 · checked against Pooka 0.3.3 and pooka_otp 1.2.0 · Nov 22, 2026"
---

## 1. Why ETS exists

An actor serialises every read through its mailbox. That is what makes it
safe, and it is also a bottleneck when hundreds of processes only want to
read: a cache, a configuration, a routing table, a counter. ETS (Erlang Term
Storage) is the BEAM's answer: in-memory tables that many processes can read
and write directly, without a message, with atomic operations for the common
updates.

`pooka_otp` 1.2.0 brings ETS to Pooka as `pooka/otp/ets`, with typed tables.
What it cannot change is the runtime's rules: a table belongs to a process,
every read copies, and two separate operations are two separate moments.

## 2. The building blocks

```pooka
import pooka/otp/ets.{Access, Kind}

visits() -> Result(Int, String) {
  let table = ets.create(Kind.Set, Access.Public)?
  let _ = ets.insert(table, "/owls", 1)?
  ets.increment(table, "/owls", 1, 0)
}
```

| Choice | Options | Meaning |
| --- | --- | --- |
| `Kind` | `Set`, `OrderedSet`, `Bag`, `DuplicateBag` | One value per key (unordered or ordered by key), or many |
| `Access` | `Private`, `Protected`, `Public` | Owner only; anyone reads, owner writes; anyone reads and writes |
| `create_with(options)` | `WriteConcurrency`, compression | Tuning for many writers |

| Operation | Atomic | Notes |
| --- | --- | --- |
| `insert`, `insert_many` | Yes | A set replaces the value at the key |
| `insert_new` | Yes | Only if the key is absent |
| `lookup`, `contains` | — | `lookup` returns a list: zero or one value for a set |
| `increment(table, key, amount, starting)` | Yes | Inserts `starting + amount` when absent |
| `compare_exchange`, `replace` | Yes | Conditional updates |
| `take`, `delete`, `delete_object`, `clear` | Yes | |
| `entries` | — | Every row, copied to the caller |
| `scan`, `resume`, `fold` | — | Batches, for large tables |
| `give_away`, `set_heir`, `owner`, `drop` | — | Ownership |

Every operation returns a `Result`: an expired handle or a refused access is
`Error`, not a crash.

## 3. How it actually works

**A table belongs to the process that created it.** When the owner exits, the
table is deleted, unless an heir was named (`set_heir`), in which case the heir
becomes the owner. A table created inside a request handler, a short-lived
worker or a test helper process vanishes with it, and every handle to it then
returns `Error`.

**Access is enforced by the VM.** A `Protected` table (a common default
choice) can be read by any process on the node and written only by its owner.
Other writers get an error, which in Pooka is an `Error` value: discarded with
`let _ =`, it is a write that silently did not happen.

**Every read copies.** `lookup` copies the stored value into the caller's
heap (large binaries excepted, which are shared). `entries` copies the whole
table. For large tables, `scan` and `fold` read in batches.

**Each call is atomic; two calls are not.** A `lookup` followed by an `insert`
is two operations, and another process can write in between. Increments,
conditional inserts and compare-and-exchange exist so that read-modify-write
happens in one step.

**Order is a property of the kind.** A `Set` is a hash table: `entries`,
`first` and `next` visit rows in no useful order. An `OrderedSet` keeps keys
sorted.

## 4. Plausible but wrong

The code is in `examples/ch09_ets`; each item is a test in
`test/tables.spec.pooka`.

### 4.1 A table owned by a process that does not stay

```pooka
table_from_worker() -> ets.Table(String, Int) {
  let made: otp.Subject(ets.Table(String, Int)) = otp.new_subject()
  let _ = otp.spawn(fn() {
    let assert Ok(table) = ets.create(Kind.Set, Access.Public)
    otp.send(made, table)
  })
  let assert Some(table) = otp.receive(made, 1000)
  table
}
```

The worker creates the table, hands it back, and finishes; the table goes with
it. The handle the caller holds now returns `Error` for every insert and
lookup. In an application this is a cache built during a request, or a table
created in `init` of something that is restarted. Fix: create tables in a
long-lived, supervised process that does nothing else (or give them an heir),
and hand out the typed handle.

### 4.2 Lookup, then insert

```pooka
let first = tables.count_wrong(table, "visits")
let second = tables.count_wrong(table, "visits")
tables.store(table, "visits", first + 1)
tables.store(table, "visits", second + 1)
```

Two processes count a visit at the same moment: both read 0, both write 1.
The test interleaves them and loses a visit. Fix: `ets.increment` for
counters, `insert_new` for "first one wins", `compare_exchange` for anything
else conditional.

### 4.3 Writing to a protected table from another process

```pooka
let _ = otp.spawn(fn() {
  let _ = ets.insert(table, key, value)
  otp.send(done, Nil)
})
```

The table was created `Protected`, the usual default, and a worker writes to
it. The insert returns `Error`, `let _ =` throws it away, and the row is never
there. Fix: `Public` when several processes must write (and atomic operations,
4.2); otherwise send writes to the owner and let readers read directly.

### 4.4 A bag where the latest value was wanted

```pooka
let assert Ok(table) = ets.create(Kind.Bag, Access.Private)
// three readings for "study" ...
ets.lookup(table, "study")   // Ok([20, 21, 22])
```

"Several values per key" sounded right for readings over time; the code reads
the first value as the current one, and the table grows forever. Fix: a `Set`
for "the latest value per key"; a bag only when you really want every row,
with something that removes old ones.

### 4.5 Expecting order from a set

Five hundred keys inserted into a `Set` come back from `entries` in hash
order, not sorted; the same keys in an `OrderedSet` come back sorted. Code that
takes "the first ten" or iterates with `first` and `next` from a `Set` gets an
arbitrary ten. Fix: `OrderedSet` when order matters, or sort what you read.

## 5. Review checklist and sources

- ☐ Every table is created by a long-lived, supervised process (or has an
  heir), never by a request, a worker or a helper that finishes
- ☐ Read-modify-write uses `increment`, `insert_new`, `compare_exchange` or
  `replace`, never `lookup` then `insert`
- ☐ The access mode matches who writes; `Result`s of writes are checked
- ☐ The table kind matches the question: `Set` for one value per key, `Bag`
  only for many, `OrderedSet` when order matters
- ☐ Large tables are read with `scan` or `fold`, not `entries`

### Sources

- `pooka/otp/ets` (pooka_otp 1.2.0): <https://hexdocs.pm/pooka_otp/>
- Erlang, `ets` module (ownership, heirs, access, atomic operations): <https://www.erlang.org/doc/apps/stdlib/ets.html>
- Erlang, Tables and Databases (Efficiency Guide): <https://www.erlang.org/doc/system/tablesdatabases.html>
- Learning Erlang from Claude, chapter 4, ETS: <https://github.com/ayarodionov/Learning-Erlang-from-Claude>
