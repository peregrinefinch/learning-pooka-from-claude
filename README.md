# Learning Pooka from Claude

A readable companion to the [Pooka](https://pooka.run) documentation, written
with Claude, an AI assistant, for people who write Pooka with one.

AI assistants are fluent at syntax, library signatures and boilerplate. What
they get wrong is quieter: code that compiles, reads well and passes the
obvious test, then fails under load, on unexpected input, or only once it is
built for production. Pooka rules out some of these mistakes; others hide in
the BEAM underneath. This book collects them, organised around concepts, with
the one thing reference documentation never includes: code that looks right
and isn't.

**Every example runs.** Each chapter has a Pooka project in
[`examples/`](examples), and every "plausible but wrong" item is a test that
shows the wrong version actually going wrong, beside the fix.

Checked against Pooka 0.3.3, `pooka_stdlib` 0.4.0, `pooka_otp` 1.2.0, `poke`
1.0.0 and Erlang/OTP 29 (November 2026).

## How each chapter is built

Every chapter has the same five parts:

1. **Why it exists.** The concept, and the problem it solves.
2. **The building blocks.** The language and library pieces, condensed.
3. **How it actually works.** What the compiler and the BEAM do underneath.
4. **Plausible but wrong.** Code that compiles and passes a happy-path test,
   why it fails, and the fix.
5. **Review checklist and sources.** What to check in real code, with links to
   where the facts come from.

## Chapters

The whole book in one file: [Learning-Pooka-from-Claude.pdf](pdf/Learning-Pooka-from-Claude.pdf).

| # | Chapter | Markdown | PDF | Examples |
| --- | --- | --- | --- | --- |
| 0 | Introduction | [md](md/00-Introduction.md) | [pdf](pdf/00-Introduction.pdf) | |
| 1 | Values and Types | [md](md/01-Values-and-Types.md) | [pdf](pdf/01-Values-and-Types.pdf) | [ch01_values](examples/ch01_values) |
| 2 | Pattern Matching | [md](md/02-Pattern-Matching.md) | [pdf](pdf/02-Pattern-Matching.pdf) | [ch02_matching](examples/ch02_matching) |
| 3 | Errors as Values | [md](md/03-Errors-as-Values.md) | [pdf](pdf/03-Errors-as-Values.pdf) | [ch03_errors](examples/ch03_errors) |
| 4 | Classes and Immutable Data | [md](md/04-Classes-and-Immutable-Data.md) | [pdf](pdf/04-Classes-and-Immutable-Data.pdf) | [ch04_classes](examples/ch04_classes) |
| 5 | Families, Interfaces and Enums | [md](md/05-Families-Interfaces-and-Enums.md) | [pdf](pdf/05-Families-Interfaces-and-Enums.pdf) | [ch05_families](examples/ch05_families) |
| 6 | Actors | [md](md/06-Actors.md) | [pdf](pdf/06-Actors.pdf) | [ch06_actors](examples/ch06_actors) |
| 7 | Processes and Mailboxes | [md](md/07-Processes-and-Mailboxes.md) | [pdf](pdf/07-Processes-and-Mailboxes.pdf) | [ch07_processes](examples/ch07_processes) |
| 8 | Supervision | [md](md/08-Supervision.md) | [pdf](pdf/08-Supervision.pdf) | [ch08_supervision](examples/ch08_supervision) |
| 9 | ETS Tables | [md](md/09-ETS-Tables.md) | [pdf](pdf/09-ETS-Tables.pdf) | [ch09_ets](examples/ch09_ets) |
| 10 | State Machines | [md](md/10-State-Machines.md) | [pdf](pdf/10-State-Machines.pdf) | [ch10_statem](examples/ch10_statem) |
| 11 | Bit Arrays and Binaries | [md](md/11-Bit-Arrays-and-Binaries.md) | [pdf](pdf/11-Bit-Arrays-and-Binaries.pdf) | [ch11_bits](examples/ch11_bits) |
| 12 | Collections and Performance | [md](md/12-Collections-and-Performance.md) | [pdf](pdf/12-Collections-and-Performance.pdf) | [ch12_collections](examples/ch12_collections) |
| 13 | Talking to Erlang | [md](md/13-Talking-to-Erlang.md) | [pdf](pdf/13-Talking-to-Erlang.pdf) | [ch13_interop](examples/ch13_interop) |
| 14 | Testing | [md](md/14-Testing.md) | [pdf](pdf/14-Testing.pdf) | [ch14_testing](examples/ch14_testing) |
| 15 | Building and Shipping | [md](md/15-Building-and-Shipping.md) | [pdf](pdf/15-Building-and-Shipping.pdf) | [ch15_shipping](examples/ch15_shipping) |
| 16 | Review Cheat Sheet | [md](md/16-Review-Cheat-Sheet.md) | [pdf](pdf/16-Review-Cheat-Sheet.pdf) | |

Chapters 1 to 3 cover the language, 4 and 5 data with shape, 6 to 8
concurrency (read in order), 9 and 10 the OTP tools, 11 and 12 data and speed,
and 13 to 15 the edges. Chapter 16 collects every checklist into one review
list.

## Running the examples

You need Pooka 0.3.3 and Erlang/OTP 27 or newer.

```sh
cd examples/ch06_actors
pooka test
```

Or every chapter at once, plus the shipping demo of chapter 15:

```sh
tools/check.sh          # all chapters
tools/check.sh ch09     # one chapter
```

The tests assert what really happens, so they double as a check on the
compiler and libraries: when a release changes behaviour, a test fails and the
text needs a look.

`tools/check_snippets.py` checks the code in the text: every Pooka block
either appears line for line in a tested example or compiles on its own;
blocks with `...` are fragments and skipped.

## Building the PDFs

The PDFs are built from `md/` with [pandoc](https://pandoc.org) 3 and headless
Google Chrome (or Chromium). Pooka code is highlighted by a KDE syntax
definition, [`tools/pooka.xml`](tools/pooka.xml), which pandoc loads with
`--syntax-definition`; it also works in Kate and KDevelop.

```sh
tools/build.sh                     # pdf/<chapter>.pdf and the whole book
CHROME=/path/to/chromium tools/build.sh
```

`tools/cheat_sheet.py` regenerates chapter 16 from the checklists of chapters
1 to 15.

## Using it with an AI assistant

- **As a review list.** Run generated code past chapter 16 before accepting
  it.
- **As a prompt.** Ask the assistant to check its code against one chapter's
  "Plausible but wrong" section, or to write a test like the ones in
  `examples/` that would expose a given failure.
- **As a check on the assistant.** When it claims something about Pooka or the
  BEAM, the sources at the end of each chapter and the examples show where to
  verify it.

## A note on accuracy

This book was written with Claude. Every "plausible but wrong" claim is a test
that runs, and every chapter was checked against the documentation it cites.
It can still contain mistakes: treat the linked documentation and the code
that runs as the authority, and please open an issue for anything wrong or out
of date.

Some chapters mention compiler issues that were open at the time of writing
(for example pooka#60, pooka#66); the examples use the workarounds and say so.

## Inspiration

The structure follows
[Learning Erlang from Claude](https://github.com/ayarodionov/Learning-Erlang-from-Claude).

## License

[MIT](LICENSE)
