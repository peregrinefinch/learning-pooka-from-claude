---
title: "Building and Shipping — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 15 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why "it works on my machine" is a build question

`pooka run` and `pooka test` run your code from the project folder, with
development dependencies loaded and the build directory on the code path. An
exported escript runs from wherever someone puts it; a shipment or a release
runs from a deployment folder, without tests or development dependencies.
Code that leans on the first environment without knowing it passes every test
and fails the first time it is shipped.

## 2. The building blocks

| Command | What you get | Includes |
| --- | --- | --- |
| `pooka run` | Your `main()`, from the project folder | Development build: tests and dev dependencies |
| `pooka test` | Every test | Development build |
| `pooka build --target prod` | `build/prod/erlang` | No tests, no dev dependencies |
| `pooka export escript` | One executable, `build/<package>` | Production build, `priv` packed inside |
| `pooka export shipment` | `build/shipment` with `entrypoint.sh` | Production build, `priv` copied |
| `pooka export release` | `build/release`, a full OTP release | Production build |

```toml
[dependencies]
pooka_stdlib = ">= 0.4.0 and < 1.0.0"      # from Hex
helper = { path = "../helper" }             # a local folder
parser = { git = "https://github.com/you/parser", tag = "v1.0.0" }

[dev-dependencies]
poke = ">= 1.0.0 and < 2.0.0"               # tests only
```

`pooka.lock` records the exact versions resolved; commit it. Exports need a
`main()` in `src/main.pooka`.

## 3. How it actually works

**Development and production builds differ in what they contain.** A
production build compiles `src/` with `[dependencies]` only. A module in
`src/` that imports a dev dependency compiles in development (where the
dependency is present) and fails in production with "unknown module".

**Relative paths are relative to the working directory.** `file.read("priv/x")`
opens `priv/x` under wherever the program was started: the project folder
under `pooka run`, any folder at all for an escript or a shipment.

**`priv` is found through the code path, except in development (0.3.3).**
`code:priv_dir(package)` returns the package's `priv` folder: unpacked next to
an escript at run time, copied into a shipment or release. In Pooka 0.3.3's
development build the folder it names does not exist (pooka#66), so the same
lookup fails under `pooka run` and `pooka test`.

**Dependency sources.** Hex packages may only depend on Hex packages. Path and
Git sources are for your own work; since Pooka 0.3.3 the root project's choice
of source for a package applies to the whole dependency graph, so a Git
checkout of a library can stand in for its Hex release everywhere.

**`ERL_FLAGS` reaches every `erl`.** Flags given to the VM through the
environment apply to every Erlang VM started while building too (for example
a `rebar.config.script` evaluation, or a `rebar3` step of another tool). A
node name meant for the running program clashes with itself in the build.
Pass VM flags to the program you start, not to the build.

## 4. Plausible but wrong

The code is in `examples/ch15_shipping`: the tests in
`test/shipping.spec.pooka` show what can be shown inside a test, and
`demo.sh` runs the exported programs from another folder.

### 4.1 A path relative to the working directory

```pooka
greeting_wrong() -> Result(String, String) {
  read("priv/greeting.txt")
}
```

Works under `pooka run` and `pooka test`, because both start in the project
folder. The same code changes into `/tmp` in the test and fails; the escript
and the shipment fail from `/tmp` too (`demo.sh`). Fix: find the package's
`priv` folder with `code:priv_dir` (one line of FFI), which works for the
escript and the shipment. Until pooka#66 is fixed, fall back to the project
folder for the development build:

```pooka
greeting() -> Result(String, String) {
  let packaged = match Priv.dir("ch15_shipping") {
    Ok(dir) -> read(dir + "/greeting.txt")
    Error(_) -> Error("the package has no priv directory")
  }
  match packaged {
    Ok(text) -> Ok(text)
    Error(_) -> read("priv/greeting.txt")
  }
}
```

For data that belongs to the deployment rather than the package
(configuration, a database), take the path from an argument or an environment
variable instead.

### 4.2 A dev dependency imported from `src`

```pooka
module main

import poke/should

main() {
  should.equal(1 + 1, 2)
}
```

An assistant reaches for a test helper inside application code. `pooka run`
and `pooka test` work; `pooka build --target prod` and every export fail with
"unknown module" (`devdep/` in the example). Fix: nothing in `src/` imports a
dev dependency; move the import into a test, or make it a real dependency.
Run `pooka build --target prod` in CI so this fails before a release does.

## 5. Review checklist and sources

- ☐ No relative file paths for packaged data; `priv` is found through
  `code:priv_dir`, deployment data through arguments or environment
- ☐ Nothing in `src/` imports a dev dependency; CI runs
  `pooka build --target prod` (or an export)
- ☐ `pooka.lock` is committed; version requirements have upper bounds
- ☐ Path and Git dependencies are not left in a package meant for Hex
- ☐ VM flags are given to the program, not exported to the whole build
  environment
- ☐ The exported program is run once, from another folder, before it ships

### Sources

- Pooka, Command line: <https://pooka.run/docs/cli/>
- Pooka, Configuration (`pooka.toml`, dependency sources, `pooka.lock`): <https://pooka.run/docs/configuration/>
- Pooka, Publishing: <https://pooka.run/docs/publishing/>
- pooka#66, the development build has no `priv` directory: <https://github.com/pooka-lang/pooka/issues/66>
- Erlang, `code:priv_dir/1`: <https://www.erlang.org/doc/apps/kernel/code.html#priv_dir/1>
- Erlang, `erl` and `ERL_FLAGS`: <https://www.erlang.org/doc/apps/erts/erl_cmd.html>
