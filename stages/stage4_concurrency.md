# Stage 4 — Many clients at once (threads, races, locks)

**You build:** a threaded server, the `INCR` command, and then you meet —
and fix — a real race condition.
**Tests:** `python -m pytest -k stage4`

## Why you care

Remember stage 0, when the second `nc` window just hung? Your server handles
one client at a time; everyone else waits in line. Real servers handle
thousands of clients simultaneously. Welcome to concurrency — the topic
behind the war stories in every OS class, and behind roughly half of all
truly nasty production bugs.

This stage is deliberately in three acts: you *plant* a concurrency bug with
your own hands, discover that it hides from you (the scariest part), force it
into the open and watch it corrupt data, then fix it. You will never un-see it.

## Concepts

- A **thread** is another line of execution inside your process, scheduled by
  the OS. Threads share memory — that's their superpower and their curse.
- A **race condition**: two threads interleave reads/writes to shared data and
  the result depends on timing. `x += 1` is secretly three steps —
  read x, add 1, write x — and another thread can sneak in between them:

  ```
  thread A: read counter → 5
  thread B: read counter → 5
  thread A: write 6
  thread B: write 6        ← two INCRs happened, counter went up by ONE
  ```

- A **lock** (mutex) makes a block of code *atomic*: only one thread inside
  at a time. Everyone else blocks at `acquire()` until it's released.
- Python's **GIL** (Global Interpreter Lock) means only one thread runs
  Python bytecode at any instant — but it does NOT save you: the OS can pause
  a thread *between* any two bytecodes, exactly in that gap between read and
  write. (Fun fact: as of Python 3.13 there's an official "free-threaded"
  build with no GIL at all, so never lean on the GIL for correctness.)

## The task — Act I: plant the bug (and fail to see it)

1. In `serve`, spawn a thread per client:
   `threading.Thread(target=handle_connection, args=(store, conn), daemon=True).start()`
   That's it — two `nc` windows work now.
2. Add `INCR key` — increment the integer stored at key, reply with the new
   value; missing key counts as 0 (so first INCR returns 1); non-integer
   value → `Error("ERR value is not an integer or out of range")`.
   Implement it the *obvious* way: read the value, add one, write it back.
3. Run the race demo — it hammers your server with 8000 concurrent INCRs:

   ```bash
   python -m pykv.server --port 6399      # terminal 1
   python tools/race_demo.py 6399         # terminal 2
   ```

   Result: **8000. Perfect score. No bug!**

   …except the bug is absolutely there. Look at your three lines: read,
   add, write. Nothing stops a thread switch between the read and the write.
   So why didn't it fire? Because CPython only switches threads every 5ms of
   pure computation or at an I/O call — and your danger window is a few
   *nanoseconds* of arithmetic wedged between two socket operations. You'll
   basically never get hit on your laptop.

   **This is the single most important thing to understand about race
   conditions: they pass your tests.** They pass code review. They run fine
   for months. Then traffic grows, or the code inside the window gets
   slower, or Python 3.13's free-threaded (no-GIL) build changes the
   scheduling — and your database starts silently eating writes at 3am.

## The task — Act II: make the invisible visible

Prove the bug is real by widening the window. Inside your INCR, between the
read and the write, add:

```python
time.sleep(0.0005)   # stand-in for ANY real work between read and write
```

(Real code has real work there: computing a hash, validating, calling
another service. The sleep just makes your window honest.) Re-run the demo:

```
expected: 8000
got:      213
LOST 7787 WRITES.
```

Sit with that number. Same code, same logic — the bug was there all along;
you just couldn't *see* it.

## The task — Act III: fix it

Add a `threading.Lock` to `Store` and make each operation atomic:

```python
with self.lock:          # acquire … release, even if an exception happens
    ...read-modify-write...
```

The cleanest design: INCR becomes a method *on the Store* (`store.incr(key)`)
that does the whole read-modify-write inside the lock — instead of the server
doing get-then-set as two separate store calls. Locking each call separately
but not the *combination* is the classic subtle mistake (it's called a
non-atomic *check-then-act*).

Re-run the demo **with the sleep still in**: exactly 8000, every time —
slower, but correct. That's the concurrency tradeoff in one run. Now delete
the sleep and move on.

## Break it on purpose

Make a deadlock: have `incr` acquire the lock and then call `self.get(key)`
which *also* tries to acquire the same lock. Freeze! Ctrl-C and read the
traceback. (Escape hatches: don't nest lock-holding calls, or use
`threading.RLock` — a re-entrant lock. Prefer "don't nest".)

## Python corner

- `threading.Thread(target=fn, args=(...), daemon=True)` — `daemon=True`
  means "don't block program exit waiting for this thread".
- `with lock:` — locks are *context managers*; `with` guarantees release even
  on exceptions. This is the same mechanism as `with open(f):` for files.
- Each client connection getting its own thread is called
  "thread-per-connection". It's simple and fine up to a few thousand clients.

## Hints

<details><summary>Hint (medium): where exactly does the lock go?</summary>

Create `self.lock = threading.Lock()` in `Store.__init__`, then wrap the body
of every public method (`get`, `set`, `delete`, `exists`, `ttl`, `incr`) in
`with self.lock:`. Coarse-grained, slightly slow, definitely correct — the
right first move. Making locking *fine-grained* is how you buy speed later,
at the price of the deadlock/race risks above.
</details>

## Stretch goals

- Count connected clients (shared counter — needs the lock! meta.) and add a
  `CLIENTS` command.
- Read about the *other* concurrency model: a single-threaded **event loop**
  (`asyncio`, or `selectors` for the raw version). Real Redis is famously
  single-threaded — no locks needed at all. Ponder: how can single-threaded
  possibly be fast? (Answer: the work is I/O-bound; one CPU spends most of
  its time waiting for the network anyway.)

## What this was in your curriculum

This IS the operating systems course: threads, scheduling, mutual exclusion,
atomicity, deadlock. You just ran the lab that professors dream of.

**Next →** [`stage5_persistence.md`](stage5_persistence.md) — surviving death.
