---
title: "Supervision — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 8 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why supervisors exist

On the BEAM, a process that meets something it cannot handle is allowed to
crash. That is safe only because something is watching: a supervisor, whose
one job is to notice a child's death and start a fresh one in its place.
Recovery code is written once, in the supervisor's configuration, instead of
being sprinkled through every function.

`pooka_otp` gives Pooka the real OTP supervisor. The decisions that matter are
few, which is why they are easy to get wrong: which children restart
together, which children restart at all, how many crashes are too many, and
how the rest of the program finds a child that has been replaced.

## 2. The building blocks

```pooka
module tree

import pooka/otp
import pooka/otp/supervisor.{Restart, Strategy}

actor Counter {
  var count: Int = 0

  be add(amount: Int) {
    count += amount
  }
}

work() -> Nil {
  otp.sleep(100)
}

counter_key() -> otp.Key(Counter) {
  otp.key("counter")
}

start() -> Result(supervisor.Supervisor, String) {
  supervisor.start(supervisor.spec(Strategy.OneForOne, [
    supervisor.actor_child("counter", counter_key(), fn() { Counter() }),
    supervisor.worker("job", fn() { Ok(otp.spawn_link(fn() { work() })) })
      .with_restart(Restart.Transient)
  ]).with_intensity(5, 10))
}
```

| Piece | Choices | Default |
| --- | --- | --- |
| `Strategy` | `OneForOne` (only the failed child), `OneForAll` (every child), `RestForOne` (the failed child and those started after it) | — |
| `Restart` | `Permanent` (always), `Transient` (after a crash only), `Temporary` (never) | `Permanent` |
| `with_intensity(restarts, seconds)` | How many restarts in how long before the supervisor gives up | 3 in 5 seconds |
| `with_shutdown(ms)` | How long a child has to stop | |
| `supervisor.worker(id, start)` | A child started by a function returning `Ok(pid)` of a linked process | |
| `supervisor.actor_child(id, key, start)` | An actor, linked, and stored under `key` | |
| `supervisor.nested(id, spec)` | A supervisor as a child | |
| `supervisor.add`, `terminate`, `restart_child`, `shutdown` | Managing a running tree | |

## 3. How it actually works

**It is OTP's supervisor.** `supervisor.start` starts a standard OTP
supervisor, linked to the caller. Children are started in order; each start
function must return the pid of a process linked to the supervisor
(`otp.spawn_link` inside the function does that).

**A restart is a new process with fresh state.** Nothing of the old process
survives: not its mailbox, not its `var` fields. Anything that must survive
lives outside the child (another process, a database, a file), and the new
child reads it when it starts.

**A restarted child is a different process.** An actor handle or a pid kept
from before the crash points at the dead process. `actor_child` stores each
new actor under its key, so `otp.get(key)` finds the current one.

**Intensity protects against crash loops.** When more than `restarts`
restarts happen within `seconds`, the supervisor stops all its children and
exits. Its own supervisor then restarts it, or, at the top, the application
stops. A low intensity turns a burst of failures into a total outage; a high
one hides a crash loop.

**Permanent means permanent.** A `Permanent` child that finishes normally is
started again, and again; a one-off job must be `Transient` or `Temporary`.

## 4. Plausible but wrong

The code is in `examples/ch08_supervision`; each item is a test in
`test/supervision.spec.pooka`.

### 4.1 One for all, for independent children

```pooka
supervisor.spec(Strategy.OneForAll, [
  supervisor.actor_child("owls", owls, fn() { Counter() }),
  supervisor.actor_child("foxes", foxes, fn() { Counter() })
])
```

The owl counter crashes and the fox counter, which was fine, is restarted
with it: its count goes from 7 to 0. In a server, one acceptor failing under
`OneForAll` restarts the listener and every connection, and a listener on port
0 comes back on a different port. Fix: `OneForOne` for independent children;
`OneForAll` or `RestForOne` only where children really depend on each other.

### 4.2 Keeping a handle across a restart

```pooka
let kept = supervision.current(pair.owls)
kept.crash()
// ... the supervisor starts a new counter ...
kept.value()     // fails: kept is the dead actor
```

The supervisor did its job, but the caller still holds the old actor. Fix:
look the actor up through its key (`otp.get(key)`) when you need it, or after
a failure; never store a supervised child's handle for long.

### 4.3 More crashes than the intensity allows

Four crashes in a quarter of a second exceed the default of three restarts in
five seconds, and the supervisor stops, taking the healthy child with it. The
test traps exits to watch it happen. Fix: size the intensity for the bursts
you expect (a network blip can crash every connection worker at once), and
fix the crash rather than raising the limit to hide a loop.

### 4.4 A permanent child that finishes

```pooka
supervisor.worker("job", fn() { Ok(otp.spawn_link(fn() { do_the_job() })) })
```

A one-off job under the default `Permanent` restart finishes, is started again,
finishes again, until the intensity runs out and the whole tree stops. Fix:
`with_restart(Restart.Transient)` for work that ends (restart it only if it
crashes), `Temporary` for work that must never repeat.

## 5. Review checklist and sources

- ☐ The strategy matches the dependencies: `OneForOne` unless children depend
  on each other
- ☐ Supervised actors are found through their key, not through handles kept
  from before
- ☐ State that must survive a restart lives outside the child
- ☐ Intensity is chosen for the expected failure bursts, and documented
- ☐ Children that finish are `Transient` or `Temporary`
- ☐ Every long-lived process belongs to a supervision tree

### Sources

- `pooka/otp/supervisor`: <https://hexdocs.pm/pooka_otp/>
- Pooka cookbook, supervise a worker: <https://pooka.run/cookbook/supervise-a-worker/>
- Erlang, Supervisor Behaviour (design principles): <https://www.erlang.org/doc/system/sup_princ.html>
- Erlang, `supervisor` module (strategies, intensity, restart types): <https://www.erlang.org/doc/apps/stdlib/supervisor.html>
