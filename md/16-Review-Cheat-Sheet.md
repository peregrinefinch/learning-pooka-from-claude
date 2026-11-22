---
title: "Review Cheat Sheet — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 16 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

Every chapter's review checklist in one place. Run generated Pooka code past
it before accepting it; each line links back to the chapter that explains it,
and each chapter's `examples/` project shows the failure it prevents.

## 1. [Values and Types](01-Values-and-Types.md)

- ☐ Integer division of possibly negative values uses floor division where buckets, pages or windows are meant
- ☐ Every byte count (lengths, offsets, limits) uses `byte_size`, not `length`
- ☐ No `==` on computed Floats; money and counts are Ints
- ☐ Numbers from input are range-checked where they are parsed
- ☐ Bytes from outside are converted with `bit_array.to_string` and the error case is handled

## 2. [Pattern Matching](02-Pattern-Matching.md)

- ☐ Guarded arms are ordered from the narrowest condition to the widest, and each arm has a test that reaches it
- ☐ Parsers of streamed input distinguish "incomplete" from "invalid"
- ☐ `[x]` is meant as "exactly one"; "at least one" is `[x, ..]`
- ☐ `let assert` appears only where a mismatch is a bug, never on input
- ☐ Literal patterns are matched against normalised values where case or parameters can vary

## 3. [Errors as Values](03-Errors-as-Values.md)

- ☐ Every `let _ =` on a `Result` has a reason a reviewer would accept; failures that mean "stop" use `?` or `match`
- ☐ Errors passed up with `?` carry the step and the input that failed
- ☐ `Option` is used for absence, `Result` for failure
- ☐ No `todo` remains in code that ships; `todo found` warnings fail CI
- ☐ All-or-nothing input is parsed with `try_map`/`try_fold`, not `filter_map`
- ☐ `let assert`, `assert` and `panic` guard invariants, not input

## 4. [Classes and Immutable Data](04-Classes-and-Immutable-Data.md)

- ☐ Constructors with several fields of one type are called through named helpers, or the fields have distinct types
- ☐ Classes with many fields have one `with_*` helper per field, and rebuilds go through them
- ☐ Every call to a method that returns a new object uses the result
- ☐ Values used as keys or compared with `==` contain only identity fields
- ☐ Generated code that "modifies" an object in a loop threads the value through, instead of calling methods for their effect

## 5. [Families, Interfaces and Enums](05-Families-Interfaces-and-Enums.md)

- ☐ Matches on class families name every member and have no `_` arm
- ☐ Code does not match interface values against concrete classes; it calls their methods
- ☐ States, modes and kinds are enums, converted from strings at the edge
- ☐ Behaviour shared by implementers of an interface lives in one function taking the interface
- ☐ Families are used for closed sets you want checked, interfaces for extension points

## 6. [Actors](06-Actors.md)

- ☐ Read-modify-write on actor state happens inside one method or behaviour
- ☐ No two actors make synchronous requests to each other; callbacks are behaviours
- ☐ Every long-lived actor is started under a supervisor and found again through its key after a restart
- ☐ State that must survive a crash is not only in an actor
- ☐ Actors are not created per request or per message without being stopped
- ☐ Slow work is done outside the actor; a request blocks every other caller while it runs

## 7. [Processes and Mailboxes](07-Processes-and-Mailboxes.md)

- ☐ Every subject is created by the process that receives from it
- ☐ Every spawned process is linked, monitored or supervised
- ☐ Requests that time out use `otp.call` or per-request tags; a timeout is treated as an unknown outcome
- ☐ Every producer is bounded by its consumer: acknowledgements, credits or a bounded queue
- ☐ Large data sent to many processes is a binary (shared) or looked up, not copied per send

## 8. [Supervision](08-Supervision.md)

- ☐ The strategy matches the dependencies: `OneForOne` unless children depend on each other
- ☐ Supervised actors are found through their key, not through handles kept from before
- ☐ State that must survive a restart lives outside the child
- ☐ Intensity is chosen for the expected failure bursts, and documented
- ☐ Children that finish are `Transient` or `Temporary`
- ☐ Every long-lived process belongs to a supervision tree

## 9. [ETS Tables](09-ETS-Tables.md)

- ☐ Every table is created by a long-lived, supervised process (or has an heir), never by a request, a worker or a helper that finishes
- ☐ Read-modify-write uses `increment`, `insert_new`, `compare_exchange` or `replace`, never `lookup` then `insert`
- ☐ The access mode matches who writes; `Result`s of writes are checked
- ☐ The table kind matches the question: `Set` for one value per key, `Bag` only for many, `OrderedSet` when order matters
- ☐ Large tables are read with `scan` or `fold`, not `entries`

## 10. [State Machines](10-State-Machines.md)

- ☐ Everything that changes how messages are handled is a phase, changed with `transition`; data holds the rest
- ☐ "After N ms in this phase" is a state timeout; "after N ms of silence" is an event timeout; "every N ms regardless" is a named timeout
- ☐ Every postponed message has a phase change that will release it, and its caller has a timeout
- ☐ Machines are started under a supervisor and reached by name
- ☐ Status queries are tested together with timeouts, not only alone

## 11. [Bit Arrays and Binaries](11-Bit-Arrays-and-Binaries.md)

- ☐ Slices kept beyond the current request (in caches, state, messages to long-lived processes) are copied with `binary:copy`
- ☐ Every `-size(n)` says `bytes` or `bits`, and the test checks the contents, not only the match
- ☐ Signedness and byte order are written out for every integer field of an external format
- ☐ Binaries are built by appending or by one `concat`, never by prepending in a loop
- ☐ Bytes from outside are converted to strings with `to_string` and its error handled (chapter 1)

## 12. [Collections and Performance](12-Collections-and-Performance.md)

- ☐ No `list.append`, `list.at`, `list.length` or `list.contains` inside a loop over a list of unbounded size
- ☐ Lookups by key use `Dict`; membership uses `Set`
- ☐ Large texts and byte sequences are built with trees or one `concat`
- ☐ Performance claims compare old and new code side by side, repeated, as ratios or counts, not one timing
- ☐ Recursion over long inputs is tail recursive or a fold

## 13. [Talking to Erlang](13-Talking-to-Erlang.md)

- ☐ Every `external` signature was checked against the foreign function's documented return values, including the error and absent cases
- ☐ Atoms, `false`, `undefined` and charlists are converted in a wrapper, not trusted into `String` or `Option`
- ☐ The standard library is used where it already wraps OTP
- ☐ FFI module names carry the package's prefix
- ☐ Each external has a test that exercises its failure path, not only its success
- ☐ Erlang code calling Pooka uses constructors and methods, never tuple layouts

## 14. [Testing](14-Testing.md)

- ☐ Each module under test has at least one property over the whole input domain, not only examples
- ☐ Tests wait for events with limits; no test depends on a sleep being long enough
- ☐ Generators include edges: negatives, zero, empty, very long, non-ASCII, split input
- ☐ No two tests use the same name, port, file or environment variable
- ☐ Every wait in a test has a limit, so a deadlock fails instead of hanging
- ☐ Tests exercise failure paths: crashes, timeouts, invalid input

## 15. [Building and Shipping](15-Building-and-Shipping.md)

- ☐ No relative file paths for packaged data; `priv` is found through `code:priv_dir`, deployment data through arguments or environment
- ☐ Nothing in `src/` imports a dev dependency; CI runs `pooka build --target prod` (or an export)
- ☐ `pooka.lock` is committed; version requirements have upper bounds
- ☐ Path and Git dependencies are not left in a package meant for Hex
- ☐ VM flags are given to the program, not exported to the whole build environment
- ☐ The exported program is run once, from another folder, before it ships

## Before accepting generated code

- ☐ Every claim the assistant makes about runtime behaviour is checked
  against the sources, or against a test like those in `examples/`
- ☐ There is a test for the failure path, not only the happy path
- ☐ `tools/check.sh` (or the project's own suite) passes on the Pooka version
  you ship with
