# PyKV — build your own Redis, learn CS by building

You are going to build a real database server in Python, from scratch, in 7 stages.
By the end you'll have a program that real Redis clients can talk to over the
network, that survives crashes, handles many clients at once, and can even
replicate data to a second server.

Every "boring" CS class topic shows up here — but only at the exact moment you
need it to make your program work:

| Stage | You build | The CS you accidentally learn |
|-------|-----------|-------------------------------|
| 0 | A TCP echo server | **Networking**: sockets, ports, what TCP actually is |
| 1 | A protocol parser | **Algorithms**: parsing, recursion, bytes vs strings |
| 2 | GET / SET / DEL | **Data structures**: hash tables (why dicts are O(1)) |
| 3 | Key expiry (TTL) | **Algorithms**: lazy vs active strategies, time |
| 4 | Many clients at once | **Operating systems**: threads, race conditions, locks |
| 5 | Crash-proof storage | **OS / databases**: files, buffering, durability, fsync |
| 6 | A second replica server | **Distributed systems**: replication, consistency, CAP |

## Setup (one time)

You need Python 3.10+ and pytest:

```bash
python3 --version        # 3.10 or newer
pip install pytest
```

## How this works

Each stage lives in `stages/`. The loop is always the same:

1. **Read the guide** — `stages/stage0_sockets.md` first.
2. **Run the tests for that stage** — they will fail. That's the starting gun.

   ```bash
   python -m pytest -k stage0
   ```

3. **Write code until the tests pass.** The starter files in `pykv/` and
   `warmup/` have `TODO` markers and docstrings telling you what to build.
4. **Play with what you built** — every stage has a "try it live" section where
   you poke your server from another terminal. This is the fun part; don't skip it.
5. Move to the next stage.

Run everything you've done so far with plain `python -m pytest` — earlier
stages should stay green as you go (that's called *regression testing*, and
you now know why people care about it).

## Rules of engagement

- **Get stuck on purpose.** Struggling for 15–20 minutes before opening a hint
  is where the learning happens. Each guide has collapsible hints, mild → spicy.
- **Debug, don't stare.** When something breaks, read
  [`DEBUGGING.md`](DEBUGGING.md) — it teaches `breakpoint()`, pdb, and how to
  spy on network bytes. Each stage guide also has a deliberate
  "break it on purpose" exercise, because watching things fail is the fastest
  way to understand how they work.
- **Use Claude/AI like a TA, not a solutions manual.** Good prompts:
  "explain what `\r\n` is doing in this protocol", "here's my code and the
  failing test, give me a hint but not the answer", "review my stage 2 code
  like a senior engineer". Bad prompt: "write stage 2 for me" — you'd be
  robbing yourself of the whole point.

## Map of the repo

```
stages/      ← the guides. Start at stage0.
warmup/      ← stage 0 lives here (throwaway echo server)
pykv/        ← the real project: protocol.py, store.py, server.py, cli.py
tests/       ← the tests. Read them! They are the exact spec of each stage.
tools/       ← helper scripts (e.g. the race-condition demo for stage 4)
DEBUGGING.md ← how to actually debug Python; read early
```

Start here → [`stages/stage0_sockets.md`](stages/stage0_sockets.md)
