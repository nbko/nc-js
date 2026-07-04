# Stage 6 (finale) — Two servers, one dataset: replication

**You build:** leader–follower replication — a second server that mirrors the
first, live.
**Tests:** none — you verify this one by hand (below). By now you can be
trusted. If you want, *write your own tests* — copy the pattern from
`tests/conftest.py`; writing a test harness is a graduation exercise in itself.

## Why you care

The moment your data lives on more than one machine, you have a
**distributed system** — and you inherit every famous problem in that field.
This stage gives you the smallest real taste: one leader that accepts writes,
one follower that mirrors it, and your own two eyes watching *replication
lag* and *stale reads* happen on your own laptop. After this, distributed
systems blog posts stop reading like fantasy novels.

## The design (leader–follower, the industry workhorse)

```
client ──writes──▶ LEADER ──forwards writes──▶ FOLLOWER
client ◀──reads──  LEADER          client ◀──reads── FOLLOWER (maybe stale!)
```

- The **follower** starts with `--replicaof localhost:6399`, connects to the
  leader *as if it were a client*, and applies whatever write commands the
  leader sends it. Your follower is just… a client with a store. You already
  built both halves!
- The **leader** treats a follower like a subscriber: every time it applies a
  write command (`SET`/`DEL`/`INCR`), it also forwards the encoded command to
  every connected follower's socket. Notice this is *exactly* the AOF idea
  from stage 5, streamed over a socket instead of into a file. Same log,
  different destination. (This is not a coincidence — replication logs and
  WALs are the same idea, and real Redis literally reuses its AOF mechanics
  here.)

## The task, in steps

1. Add a `REPLICAOF`-lite handshake. Simplest version: a follower sends a
   special command `SYNC` to the leader. The leader responds by (a) dumping
   its current dataset as a stream of `SET` commands, then (b) registering
   that socket in a `followers` list to receive all future writes.
2. On the leader, after every successful write command, `sendall` the encoded
   command to every follower (drop followers whose socket errors — they
   disconnected).
3. Follower mode: after connecting and sending `SYNC`, run a loop that decodes
   commands from the leader and applies them to the local store — while ALSO
   serving normal clients on its own port (threads! stage 4 pays off).
4. Optional polish: make the follower reject write commands from normal
   clients (`Error("READONLY You can't write against a read only replica.")`
   — that's the real Redis message).

## Verify by hand

```bash
python -m pykv.server --port 6399                                # leader
python -m pykv.server --port 6400 --replicaof localhost:6399     # follower

python -m pykv.cli 6399     # → SET city tokyo
python -m pykv.cli 6400     # → GET city  →  tokyo   🎉
```

## Watch the famous problems happen

- **Replication lag / stale reads**: add `time.sleep(2)` before the follower
  applies each command. `SET x 1` on the leader, immediately `GET x` on the
  follower → `(nil)`. Your system is now *eventually consistent*. That phrase
  from every system-design interview — you just built it.
- **Split brain**: kill the leader. The follower still has data, but nobody
  accepts writes. Should the follower promote itself? What if the leader was
  only *sleeping* and comes back, and both accept writes? Congratulations,
  you've rediscovered why consensus algorithms (Raft, Paxos) exist. (Reading:
  "In Search of an Understandable Consensus Algorithm" — the Raft paper — is
  genuinely readable after this project.)
- **Lost writes on failover**: leader takes a write, dies before forwarding
  it. The follower never saw it. Durable replication needs
  acknowledgements — which slows writes down. CAP theorem, meet your student.

## Where to go from here

You now have a codebase that is *yours* to grow. Great next arcs, roughly in
order of ambition:

- **Event loop rewrite**: replace threads with `selectors` or `asyncio` —
  build the actual architecture of Redis/nginx/Node.
- **Sharding**: run 3 servers, route keys by `hash(key) % 3` in a client-side
  proxy. Then ask: what happens when I add a 4th server? (→ consistent
  hashing — a beautiful algorithm, and very buildable.)
- **New data types**: lists (`LPUSH`/`RPOP` — build a job queue!), hashes,
  sets. Each is a data-structures lesson.
- **Benchmark it**: write a load generator, measure requests/sec, profile
  with `python -m cProfile`, find your bottleneck. (Performance work is the
  most addictive debugging there is.)
- Compare notes with reality: the Redis source is famously readable C, and
  "Build Your Own Redis" / CodeCrafters exist for other languages when you
  want to repeat this in Go or Rust.

## What this was in your curriculum

Distributed systems, the whole course: replication, consistency models,
failure detection, consensus, CAP. Except this time you watched each concept
break on your own machine, which is the only way anyone truly learns them.
