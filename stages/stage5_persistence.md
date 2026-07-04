# Stage 5 — Surviving death (persistence / the append-only file)

**You build:** an append-only log so your data survives the server being
killed and restarted.
**Tests:** `python -m pytest -k stage5`

## Why you care

Back in stage 2 you killed your server and lost everything, because your data
lived only in RAM. **Durability** — data surviving a crash — is the "D" in
the famous ACID acronym, and it's the defining difference between "a dict
with a network cable" and *a database*.

The technique you'll build — write every change to a log file before/as you
apply it, and replay the log on startup — is called an **append-only file**
(AOF) in Redis, and a **write-ahead log (WAL)** in Postgres, SQLite, MySQL,
Kafka… It is arguably the single most important idea in database engineering,
and it's about 30 lines of Python.

## The idea

```
On every write command:   append "SET name sole" to a file, then apply it.
On startup:               read the file top to bottom, re-apply every command.
```

The current state of the database = the sum of everything that ever happened
to it. (This idea has a fancy modern name — *event sourcing* — and a familiar
implementation you already use: **git**, where the repo state is the sum of
the commits.)

What do we write in the file? We already *have* a format for representing
commands as bytes… RESP! Reuse `encode()`/`decode()` from stage 1. Log
`["SET", "name", "sole"]` as the exact same bytes a client would have sent.

## The task

1. `python -m pykv.server --port 6399 --aof data.aof` — the `--aof` flag is
   already parsed for you and arrives at `serve(port, aof_path=...)`.
2. On startup, if the file exists: read it, decode command after command
   (your stage-1 `decode` in a loop), and apply each with `handle_command`.
3. While running: append every **state-changing** command (`SET`, `DEL`,
   `INCR`) to the file — encoded with your stage-1 `encode`. Reads (`GET`,
   `PING`…) don't go in the log. Why not? (Two reasons — think, then see hints.)
4. `.flush()` after each append (see the exercise below for why).

## Break it on purpose — the buffering lesson (do not skip this one)

Write it *without* `.flush()` first. Then: start the server, `SET a 1`, and
kill the server with `kill -9 <pid>` (find the pid with `ps aux | grep pykv`).
Restart. **Your data is gone** — even though you "wrote" it to the file!

Here's why, and it's pure operating systems: `f.write()` usually doesn't
write to disk. It copies bytes into a buffer *inside your process*; the
buffer is flushed to the OS when full (or on clean close). `kill -9` gives
the process no chance to flush → bytes evaporate. The fix ladder:

| level | call | survives |
|-------|------|----------|
| Python buffer | `f.write()` | nothing, until flushed |
| OS page cache | `f.flush()` | your process dying (kill -9) ✅ |
| actual disk | `os.fsync(f.fileno())` | the whole machine losing power |

Every real database has a knob for this exact tradeoff (Redis:
`appendfsync always/everysec/no`) because `fsync` on every write is *slow* —
durability vs throughput is a genuine dilemma, not a solved problem.
For our tests, `flush()` is enough.

## Try it live

```bash
python -m pykv.server --port 6399 --aof data.aof
# SET some keys via the CLI, then Ctrl-C the server, restart it:
python -m pykv.server --port 6399 --aof data.aof
# GET them — they're back!
cat data.aof            # look at it — it's just RESP, you can read it
```

## Python corner

- Open in **binary** mode: `open(path, "ab")` (append-bytes) for logging,
  `open(path, "rb")` for replay. RESP is bytes; text mode would mangle `\r\n`.
- `os.path.exists(path)` / `pathlib.Path(path).exists()`.
- File handles are another `with`-statement citizen, but here you keep one
  open for the server's lifetime — where do you store it? (The `Store`, or a
  small `AOF` class of its own — your call. A dedicated class is cleaner.)

## Hints

<details><summary>Hint 1: why not log reads?</summary>

1. Replaying `GET` does nothing to the state — it'd be wasted space and time.
2. The log would grow with *traffic* instead of with *changes* — reads
   usually outnumber writes 100:1.
</details>

<details><summary>Hint 2 (medium): replay loop</summary>

```python
data = open(path, "rb").read()
while data:
    parsed = decode(data)
    if parsed is None: break          # truncated final write (crash mid-append!)
    parts, data = parsed
    handle_command(store, parts)
```

Note that `if parsed is None: break` — a crash can leave *half a command* at
the end of the file. Tolerating a torn final record is real WAL-recovery
behavior.
</details>

<details><summary>Hint 3 (medium): where to hook logging</summary>

In `handle_command`, after a write command succeeds, append it. Careful:
log only on *success* (a `SET` with a syntax error shouldn't be replayed).
And during startup replay you must NOT re-log every command — a flag or a
separate "apply without logging" path solves it.
</details>

## Stretch goals

- **Compaction**: after a million `INCR counter`, the log holds a million
  entries but the state is one key. Write `BGREWRITEAOF`-lite: dump the
  current store as fresh `SET` commands to a new file, atomically swap
  (`os.rename` — which is atomic on POSIX; another OS gem). This is log
  compaction — Kafka's, and Redis's, real feature.
- Store TTLs in the log too (`SET k v PX ...`) and think about why replaying
  an *absolute* deadline beats replaying a *relative* one after a restart.

## What this was in your curriculum

File systems, buffering, page cache, fsync (OS); write-ahead logging and
crash recovery (Databases); event sourcing (Software architecture).

**Next →** [`stage6_replication.md`](stage6_replication.md) — the finale:
two servers, one dataset.
