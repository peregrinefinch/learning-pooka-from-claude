---
title: "Processes and Mailboxes — A Readable Companion to the Pooka Docs"
subtitle: "Chapter 7 · checked against Pooka 0.3.3 · Nov 22, 2026"
---

## 1. Why you still need plain processes

Actors cover the common case: state behind a mailbox. Below them, `pooka_otp`
gives the BEAM's primitives with types: start a process, send it messages
through a typed `Subject`, wait for an answer with a timeout, watch a process
die. Servers, pipelines, fan-out work and anything with timing (a deadline,
a retry, a producer that must slow down) are built from these.

They are also where the BEAM's rules show through Pooka's types: a process
that fails alone fails silently, a timed-out answer still arrives later, and a
mailbox has no limit.

## 2. The building blocks

| Function | What it does | Notes |
| --- | --- | --- |
| `otp.spawn(fn)` | Starts a process | Nobody hears if it fails |
| `otp.spawn_link(fn)` | Starts a linked process | Its failure takes the caller down too |
| `otp.new_subject()` | A typed address in the current process | Only this process can receive from it |
| `otp.send(subject, message)` | Sends a message | Never fails, even to a dead process |
| `otp.receive(subject, ms)` | Waits up to `ms` for a message | `None` on timeout |
| `otp.receive_forever(subject)` | Waits without limit | |
| `otp.call(subject, make, ms)` | Sends a request with a fresh reply address and waits | `Error(Timeout)` or `Error(Down(reason))` |
| `otp.monitor(pid)`, `otp.wait_down(m, ms)` | Watches a process | `ProcessDown(pid, reason)` |
| `otp.link`, `otp.trap_exits(True)` | Ties lifetimes; turns exits into messages | Chapter 8 |
| `otp.mailbox_size()` | Messages waiting for the current process | For measuring |
| `otp.send_after`, `otp.schedule` | A message later | Timers |

```pooka
module doubler

import pooka/otp

class Ask(reply: otp.Subject(Int), n: Int)

// The worker makes its own subject and hands it out.
start() -> otp.Subject(Ask) {
  let ready: otp.Subject(otp.Subject(Ask)) = otp.new_subject()
  let _ = otp.spawn_link(fn() {
    let inbox: otp.Subject(Ask) = otp.new_subject()
    otp.send(ready, inbox)
    serve(inbox)
  })
  let assert Some(inbox) = otp.receive(ready, 1000)
  inbox
}

serve(inbox: otp.Subject(Ask)) -> Nil {
  let Ask(reply, n) = otp.receive_forever(inbox)
  otp.send(reply, n * 2)
  serve(inbox)
}

double_once(worker: otp.Subject(Ask)) -> Result(Int, otp.CallError) {
  otp.call(worker, fn(reply) { Ask(reply, 21) }, 1000)
}
```

## 3. How it actually works

**A subject is an owner and a tag.** `otp.new_subject()` is the current
process plus a unique reference. Sending puts a message tagged with that
reference in the owner's mailbox; receiving waits for a message with that tag.
Only the owner can receive: any other process gets an error
(`pooka_otp_not_owner`). Subjects are made by the process that will read them
and then handed to whoever writes.

**Sending never fails.** A message to a process that has died is dropped. The
sender learns nothing, unless it monitors the receiver or waits for a reply
with a timeout.

**Messages are copied.** Sending copies the message into the receiver's heap,
except large binaries (over 64 bytes), which are shared by reference.

**Ordering is per pair.** Messages from one process to another arrive in the
order sent. Nothing is promised across different senders, or through a third
process.

**A timeout means "I stopped waiting".** The request may still be done, and
its answer may still come. `otp.receive` on a subject reused for the next
request will find that old answer first. `otp.call` makes a fresh, revocable
reply address per request and drops replies that arrive after the timeout.

**A mailbox has no limit.** A process that receives faster than it can handle
keeps every waiting message in memory. There is no backpressure unless the
program builds it: acknowledgements, credits, or a bounded queue.

## 4. Plausible but wrong

The code is in `examples/ch07_processes`; each item is a test in
`test/processes.spec.pooka`.

### 4.1 Receiving from someone else's subject

```pooka
let _ = otp.spawn(fn() {
  let mine: otp.Subject(Int) = otp.new_subject()
  otp.send(made, mine)
  ...
})
let assert Some(theirs) = otp.receive(made, 1000)
otp.receive(theirs, 10)    // fails: this process does not own it
```

A subject looks like a channel anyone may read, and an assistant will pass one
to a worker "to receive replies on". Only the process that made it can receive
from it. Fix: the receiving process makes the subject and sends it to the
writer, as the test's setup does.

### 4.2 Fire and forget

```pooka
let _ = otp.spawn(fn() {
  let assert True = False
  otp.send(done, 1)
})
otp.receive(done, 200)    // None, and no reason why
```

The worker crashed and the answer simply never comes. With a longer timeout,
the caller waits for nothing. Fix: link it (and let a supervisor deal with the
failure), or monitor it and wait for `ProcessDown`, which says how it ended.

### 4.3 One reply subject for many requests

```pooka
ask_wrong(worker: otp.Subject(Ask), reply: otp.Subject(Int), n: Int, delay: Int, timeout: Int) -> Option(Int) {
  otp.send(worker, Ask(reply, n, delay))
  otp.receive(reply, timeout)
}
```

The first request times out after 20 ms; the worker answers it at 100 ms. The
second request reads that late answer, so asking for 2 doubled returns 2.
Fix: `otp.call`, which uses a fresh reply address per request and drops
answers that come too late; or tag each request and ignore answers to older
tags.

### 4.4 A producer faster than its consumer

```pooka
flood(consumer: otp.Subject(Work), count: Int) -> Nil {
  match count {
    0 -> Nil
    _ -> {
      otp.send(consumer, Item(count))
      flood(consumer, count - 1)
    }
  }
}
```

The consumer takes a millisecond per item; the producer sends 2,000 at once.
More than a thousand sit in the consumer's mailbox, and with a real stream
that is unbounded memory. Fix: pace the producer: send a batch, then wait for
the consumer to acknowledge it before sending more (`paced` keeps the backlog
at the batch size).

## 5. Review checklist and sources

- ☐ Every subject is created by the process that receives from it
- ☐ Every spawned process is linked, monitored or supervised
- ☐ Requests that time out use `otp.call` or per-request tags; a timeout is
  treated as an unknown outcome
- ☐ Every producer is bounded by its consumer: acknowledgements, credits or a
  bounded queue
- ☐ Large data sent to many processes is a binary (shared) or looked up, not
  copied per send

### Sources

- `pooka/otp`: <https://hexdocs.pm/pooka_otp/>
- Pooka cookbook, fan out work: <https://pooka.run/cookbook/fan-out-work/>
- Erlang, Processes (Reference Manual): <https://www.erlang.org/doc/system/ref_man_processes.html>
- Erlang, Processes (Efficiency Guide, message copying): <https://www.erlang.org/doc/system/eff_guide_processes.html>
- Erlang, process aliases: <https://www.erlang.org/doc/apps/erts/erlang.html#alias/0>
