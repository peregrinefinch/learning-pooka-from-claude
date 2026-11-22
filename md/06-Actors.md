---
title: "Actors — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 6 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why actors exist

Values never change, but the world does: a lamp is switched on, a counter
goes up, a connection opens. On the BEAM, changing things live inside
processes, each with its own memory and a mailbox. A Pooka `actor` is such a
process, written as a class: `var` fields hold its state, and nobody outside
can touch them; every outside call is a message, handled one at a time.

That one-at-a-time rule is what makes an actor safe, and it is also where
plausible code goes wrong: a read and a write sent as two messages are two
moments, two actors waiting for each other wait forever, and an actor is a
process, which outlives every variable that refers to it.

## 2. The building blocks

```pooka
actor Counter {
  var count: Int = 0

  be add(amount: Int) {
    count += amount
  }

  value() -> Int {
    count
  }

  increment() -> Int {
    count += 1
    count
  }
}
```

| Piece | Meaning |
| --- | --- |
| `actor Counter { ... }` | A class whose instances are processes |
| `Counter()` | Starts the process; returns once it is initialised |
| `var count: Int = 0` | State only the actor can read and change |
| `let name: String` + `new(...)` | Fields fixed at construction, as in classes |
| `be add(...)` | A behaviour: the caller sends a message and goes on at once |
| `value() -> Int` | A request: the caller waits for the answer |
| `actor Heater with Controller` | Actors keep interfaces like classes |
| `supervisor.actor_child(...)` | Starts an actor under a supervisor (chapter 8) |

## 3. How it actually works

The mechanics below come from the runtime in Pooka 0.3.3
(`pooka_runtime_ffi.erl`, `actor_start`, `actor_call`, `actor_loop`).

**Starting.** `Counter()` spawns a process with a monitor, waits until the
initialiser has run, then drops the monitor. The actor is **not linked** to the
process that made it: if it crashes later, nobody is told, and if its creator
crashes, the actor keeps running.

**One message at a time.** The actor's loop takes one message, runs the
method, and loops. A request is a message carrying a monitor reference; the
reply goes back with that reference. A behaviour is a message with no reply.

**Requests wait without a timeout.** The caller waits for the reply or for
the actor's death, however long that takes. If the actor dies while it waits,
the caller exits with `pooka_actor_call_failed`. If the actor is busy waiting
for something that waits for this caller, both wait forever.

**A call to itself runs directly.** Inside an actor, calling one of its own
methods runs it in place, not as a message, so an actor cannot deadlock on
itself.

**Ordering.** Messages from one sender arrive in the order they were sent;
nothing is promised between different senders. Two clients' messages
interleave however the scheduler runs them.

**Lifetime.** An actor is a process. It is not garbage collected when the last
variable referring to it goes away; it runs until it crashes or is stopped
(for example by its supervisor).

## 4. Plausible but wrong

The code is in `examples/ch06_actors`; each item is a test in
`test/actors.spec.pooka`.

### 4.1 Read in one message, write in another

```pooka
increment_wrong(counter: Counter) -> Nil {
  let now = counter.value()
  counter.set(now + 1)
}
```

Correct with one client. With two, both can read the same value before either
writes, and one increment is lost. The test interleaves two clients and the
counter ends at 1, not 2. Fix: do the read and the write in one method inside
the actor (`increment()`), or send a behaviour that does both (`add(1)`).

### 4.2 Actors that call each other

```pooka
ask(depth: Int) -> Int {
  match #(peer, depth < 3) {
    #(Some(other), True) -> other.ask(depth + 1)
    _ -> depth
  }
}
```

Relay A asks B, B asks A. A is busy waiting for B's answer, so B's request to
A sits in A's mailbox, and B waits for A: neither ever answers. Requests have
no timeout, so the caller hangs too (the test runs it in its own process and
gives up after 300 ms). Fix: keep synchronous requests flowing one way (a
hierarchy), and send callbacks as behaviours with a subject to answer on
(`tell(depth, answer)`).

### 4.3 An actor that crashed, used as if it had not

```pooka
counter.crash()
counter.add(1)       // no error: the message goes to a process that is gone
counter.value()      // the caller exits: pooka_actor_call_failed
```

Behaviours sent to a dead actor vanish without a word; requests take the
caller down with them. Nothing restarts the actor, because nothing is linked
to it. Fix: start it under a supervisor with `supervisor.actor_child`, and
look it up through its key after a failure (chapter 8). Its state starts
again; keep anything that must survive a crash outside it.

### 4.4 An actor per request

```pooka
list.map(list.range(0, 1000), fn(_) { Counter() })
```

Each call starts a process that lives until it is stopped. Created per
request, per message or per test case and then forgotten, they accumulate:
the test sees at least a thousand more processes afterwards. Fix: long-lived
actors owned by a supervisor, or a plain value when there is no state to
protect, or an explicit stop when the work is done.

## 5. Review checklist and sources

- ☐ Read-modify-write on actor state happens inside one method or behaviour
- ☐ No two actors make synchronous requests to each other; callbacks are
  behaviours
- ☐ Every long-lived actor is started under a supervisor and found again
  through its key after a restart
- ☐ State that must survive a crash is not only in an actor
- ☐ Actors are not created per request or per message without being stopped
- ☐ Slow work is done outside the actor; a request blocks every other caller
  while it runs

### Sources

- Tour of Pooka, chapter 6 (actors): <https://pooka.run/tour/>
- Pooka cookbook, a counter actor: <https://pooka.run/cookbook/counter-actor/>
- Pooka cookbook, supervise a worker: <https://pooka.run/cookbook/supervise-a-worker/>
- Pooka runtime, `actor_start`, `actor_call`, `actor_loop`: <https://github.com/pooka-lang/pooka/blob/main/src/compiler/codegen/pooka_runtime_ffi.erl>
- Erlang, Processes (message ordering): <https://www.erlang.org/doc/system/ref_man_processes.html>
