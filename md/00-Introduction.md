---
title: "Introduction — A Readable Companion to the Pooka Docs"
subtitle: "Learning Pooka from Claude · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## Why this book exists

AI assistants write a growing share of everyday code, and they are fluent at
the parts a textbook spends most pages on: syntax, library signatures,
boilerplate. What they get wrong is quieter. The code compiles, reads well and
passes the obvious test, then fails under load, on unexpected input, or only
once it is built for production.

Pooka makes some of these mistakes harder. Values never change, matches must
cover every case of a family, errors are values, and the compiler says so when
a `Result` is dropped. It makes others easier to miss, because it runs on the
BEAM: an actor is a process that nobody supervises unless you ask, a request to
an actor waits without a timeout, a slice of a binary keeps the whole binary
alive, and an Erlang function behind an `external` declaration is trusted to
return what its signature says.

Judging generated Pooka code takes knowing how the language and the runtime
actually behave. This book collects that knowledge, organised around concepts,
with the one thing reference documentation never includes: code that looks
right and isn't.

## How each chapter is built

Every chapter has the same five parts:

1. **Why it exists.** The concept, and the problem it solves.
2. **The building blocks.** The language and library pieces, condensed.
3. **How it actually works.** What the compiler and the BEAM do underneath.
4. **Plausible but wrong.** Code that compiles and passes a happy-path test,
   why it fails, and the fix.
5. **Review checklist and sources.** What to check in real code, with links to
   where the facts come from.

The "Plausible but wrong" section is the heart of each chapter. Every example
there is the kind of code an assistant (or a tired human) produces readily.

## Every example runs

Each chapter has a Pooka project in `examples/`. Every "plausible but wrong"
item is a test there: it shows the wrong version actually going wrong, beside
the fix, so a reader can run it, change it, and see for themselves.

```sh
cd examples/ch06_actors
pooka test
```

`tools/check.sh` runs every chapter's tests, and `tools/check_snippets.py`
checks the code in the text: every block either appears in a tested example
or compiles on its own. Because the tests assert what really happens, they
also check the compiler: when a release changes behaviour, a test fails and
the book needs a look.

## How to read it

| Part | Chapters | Read when |
| --- | --- | --- |
| The language | 1 Values and Types · 2 Pattern Matching · 3 Errors as Values | First |
| Data with shape | 4 Classes and Immutable Data · 5 Families, Interfaces and Enums | After the language |
| Concurrency | 6 Actors · 7 Processes and Mailboxes · 8 Supervision | In order |
| OTP tools | 9 ETS Tables · 10 State Machines | After chapter 8 |
| Data and speed | 11 Bit Arrays and Binaries · 12 Collections and Performance | Any time |
| Edges | 13 Talking to Erlang · 14 Testing · 15 Building and Shipping | When you need them |
| Reference | 16 Review Cheat Sheet | When reviewing code |

If you know Erlang or Elixir, chapters 6 to 11 will feel familiar underneath;
read them for where Pooka's surface differs from the runtime you know. If you
know Gleam, chapters 4 to 6 are the new ground.

## Using it with an AI assistant

- **As a review list.** Chapter 16 collects every checklist. Run generated code
  past it before accepting it.
- **As a prompt.** Ask the assistant to check its code against one chapter's
  "Plausible but wrong" section, or to write a test like the ones in
  `examples/` that would expose a given failure.
- **As a check on the assistant.** When it claims something about how Pooka or
  the BEAM behaves, the sources at the end of each chapter, and the examples,
  show where to verify it.

## Conventions

- Facts were checked against Pooka 0.3.3, `pooka_stdlib` 0.4.0, `pooka_otp`
  1.2.0, `poke` 1.0.0 and Erlang/OTP 29, by running the examples, and against
  the documentation each chapter cites. Behaviour that changed after 0.3.3 is
  marked.
- Code in sections 1 to 3 is short and shows one idea. Code in section 4 is
  taken from `examples/`, where it compiles and runs.
- "The VM" means the BEAM, Erlang's virtual machine, which runs Pooka.

## A note on accuracy

This book was written with Claude, an AI assistant. Every "plausible but wrong"
claim is a test that runs, and every chapter was checked against the
documentation it cites. It can still contain mistakes. Treat the linked
documentation and the code that runs as the authority, and please report
errors.
