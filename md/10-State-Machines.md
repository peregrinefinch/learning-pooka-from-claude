---
title: "State Machines — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 10 · checked against Pooka 0.3.3 and pooka_otp 1.2.0 · Nov 22, 2026"
---

## 1. Why state machines get their own behaviour

Many processes are state machines without saying so: a door that is open or
closed, a connection that is handshaking, ready or draining, a charger that is
idle, charging or faulted. Written as an actor, the phase is one more field,
and every message handler checks it. OTP's `gen_statem` makes the phase
first-class, and in exchange gives three things an actor has to build by
hand: timeouts that know about phases, postponing a message until the phase
changes, and internal events.

`pooka_otp` 1.2.0 brings it to Pooka as `pooka/otp/statem`, typed by phase,
data and message. Its power is in rules about what cancels what, and that is
where plausible code goes wrong.

## 2. The building blocks

```pooka
import pooka/otp/statem

enum Door {
  Closed,
  Opened
}

class DoorEvent {}
class Open is DoorEvent {}
class AutoClose is DoorEvent {}

handle(phase: Door, data: Nil, event: DoorEvent) -> statem.Step(Door, Nil, DoorEvent) {
  match event {
    Open -> {
      let close: DoorEvent = AutoClose()
      statem.transition(Door.Opened, data).with_actions([statem.state_timeout(100, close)])
    }
    AutoClose -> statem.transition(Door.Closed, data)
  }
}
```

| Step | Meaning |
| --- | --- |
| `statem.stay(data)` | Same phase, new data |
| `statem.transition(phase, data)` | New phase (and data) |
| `statem.stop()`, `statem.fail(reason)` | Stop normally, or with an error |
| `.with_actions([...])` | Actions to run, in order |

| Action | Cancelled by |
| --- | --- |
| `event_timeout(ms, message)` | Any other event arriving first |
| `state_timeout(ms, message)` | A change of phase |
| `named_timeout(name, ms, message)` | Only its own cancel or replacement |
| `postpone()` | Retried after the next change of phase |
| `internal(message)` | Handled before the next external message |
| `hibernate()` | |

`statem.start(statem.spec(init, handle))` starts a machine linked to the
caller; `statem.send`, `statem.call`, `statem.shutdown`; `supervisor.statem`
starts one under a supervisor, and `with_name` makes it reachable by name
after a restart.

## 3. How it actually works

**It is `gen_statem` with one handler.** The machine keeps the current phase
and data. Every message runs `handle(phase, data, message)`; the step it
returns decides the next phase and data and lists actions.

**A change of phase is what the runtime watches.** `transition` to a phase
different from the current one is a state change: postponed messages are
tried again, and the state timeout is cancelled. `stay`, whatever it does to
the data, is not: a phase hidden inside the data is invisible to the runtime.

**Three timeouts, three lifetimes.** An event timeout fires only if nothing
else arrives first; any event, a status query included, cancels it. A state
timeout lives until the phase changes. A named timeout lives until it fires,
is replaced or is cancelled, across phase changes.

**Postponed messages wait for a change of phase.** A postponed message stays
in the machine's queue and is offered again after the next state change, not
after the next data change, and not on a timer.

**Typed messages need the parent type.** Actions carry the machine's message
type. A subclass value built inline (`statem.internal(Tick())`) is typed as
the subclass; bind it as the message type first (`let tick: Command = Tick()`)
in Pooka 0.3.3.

## 4. Plausible but wrong

The code is in `examples/ch10_statem`; each item is a test in
`test/machines.spec.pooka`.

### 4.1 An event timeout for "after a while in this state"

```pooka
Open -> {
  let close: DoorEvent = AutoClose()
  statem.transition(Door.Opened, data).with_actions([statem.event_timeout(100, close)])
}
```

The door should close itself 100 ms after opening. A dashboard asks for its
status every 20 ms; each question is an event, each event cancels the event
timeout, and the door stays open as long as anyone is watching. The test
without a watcher passes. Fix: `state_timeout`, which only a change of phase
cancels.

### 4.2 The phase kept in the data

```pooka
gate_wrong(phase: Gate, locked: Bool, event: GateEvent) -> statem.Step(Gate, Bool, GateEvent) {
  match event {
    Pass(reply) -> match locked {
      True -> statem.stay(locked).with_actions([statem.postpone()])
      False -> { ... }
    }
    Unlock -> statem.stay(False)
  }
}
```

The lock is a Boolean in the data, as it would be in an actor. Requests to
pass are postponed while locked, then the gate is unlocked with `stay`: no
change of phase, so the postponed requests are never tried again and their
callers wait forever. Fix: make what decides behaviour a phase
(`Locked`/`Unlocked`) and unlock with `transition`.

### 4.3 A state timeout as a heartbeat

```pooka
Beat -> statem.stay(beats + 1).with_actions([statem.state_timeout(50, beat)])
```

A heartbeat every 50 ms, rearmed after each beat. The machine also switches
phase every 20 ms, and each switch cancels the state timeout: after the first
transition, no beat ever comes again. Fix: `named_timeout("heartbeat", ...)`,
which survives phase changes.

## 5. Review checklist and sources

- ☐ Everything that changes how messages are handled is a phase, changed with
  `transition`; data holds the rest
- ☐ "After N ms in this phase" is a state timeout; "after N ms of silence" is
  an event timeout; "every N ms regardless" is a named timeout
- ☐ Every postponed message has a phase change that will release it, and its
  caller has a timeout
- ☐ Machines are started under a supervisor and reached by name
- ☐ Status queries are tested together with timeouts, not only alone

### Sources

- `pooka/otp/statem` (pooka_otp 1.2.0): <https://hexdocs.pm/pooka_otp/>
- Erlang, `gen_statem` Behaviour (design principles): <https://www.erlang.org/doc/system/statem.html>
- Erlang, `gen_statem` module (timeouts, postpone, state change): <https://www.erlang.org/doc/apps/stdlib/gen_statem.html>
- Learning Erlang from Claude, chapters 5 and 13, gen_statem: <https://github.com/ayarodionov/Learning-Erlang-from-Claude>
