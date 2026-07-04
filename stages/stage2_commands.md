# Stage 2 — A real database server: GET, SET, DEL

**You build:** the `Store` class in `pykv/store.py`, and the server loop +
command dispatch in `pykv/server.py`.
**Tests:** `python -m pytest -k stage2`

## Why you care

This is the stage where the project becomes *a thing*. At the end you run:

```bash
python -m pykv.server --port 6399
```

…and in another terminal your own CLI (or even the real `redis-cli` if you
have it installed!) can talk to it:

```bash
python -m pykv.cli 6399
pykv:6399> SET name sole
OK
pykv:6399> GET name
sole
```

You will have built a key-value database. Memcached, DynamoDB, and Redis
itself are — at their core — fancy versions of what you finish today.

## Concepts

- **The hash table** is the whole reason key-value stores are fast. Python's
  `dict` *is* a hash table: `d[key]` doesn't scan every key, it runs `hash(key)`
  to jump straight to a bucket — O(1) average, no matter if there are 10 keys
  or 10 million. This single data structure powers caches, database indexes,
  Python's own attribute lookup… Want to feel it? Time `key in list` vs
  `key in dict` for a million entries.
- **Request/response loop**: your server is now: recv bytes → decode (stage 1)
  → dispatch on command name → mutate/read the store → encode reply → send.
  Every server you'll ever build professionally has this exact skeleton.

## The task

Two files, three parts:

1. **`pykv/store.py`** — a `Store` class holding a dict. Implement `set`,
   `get`, `delete` (takes multiple keys, returns how many existed), `exists`.
   Pure Python, no sockets — unit-testable in isolation. (Notice how nice it
   is to test logic that isn't tangled up with networking. That separation is
   deliberate — it's called *layering*.)
2. **`pykv/server.py` → `handle_command(store, parts)`** — `parts` is the
   decoded command, e.g. `["SET", "name", "sole"]`. Dispatch and return the
   reply value (the `encode`-able Python value). Commands, case-insensitive:

   | Command | Reply |
   |---------|-------|
   | `PING` | `SimpleString("PONG")` |
   | `ECHO msg` | the msg (bulk string) |
   | `SET key value` | `SimpleString("OK")` |
   | `GET key` | the value, or `None` if missing |
   | `DEL key [key ...]` | integer: how many were deleted |
   | `EXISTS key` | integer 0 or 1 |
   | anything else | `Error("ERR unknown command 'X'")` |
   | wrong number of args | `Error("ERR wrong number of arguments for 'x'")` |

3. **`pykv/server.py` → `handle_connection` and `serve`** — the stage 0
   accept-loop shape, plus the buffering pattern from the stage 1 guide
   (`buffer += recv; while a full command decodes: handle it`).

One client at a time is fine for now (that's stage 4's problem).

## Try it live

- `python -m pykv.cli 6399` — your protocol code from stage 1 is doing the
  talking on both ends of this conversation.
- Raw mode, so you see the actual protocol:
  `printf '*3\r\n$3\r\nSET\r\n$1\r\na\r\n$1\r\n1\r\n' | nc localhost 6399`
- Kill the server and restart it. Your data is gone! Of course it is — it
  lived in a dict, in RAM, in a process that died. Sit with how *fragile*
  that is. Stage 5 fixes it, and now you know why databases are hard.

## Break it on purpose

1. Send half a command: with `nc`, type `*1` and Enter… then wait. Your server
   should be patiently waiting for more bytes, not crashing. Now finish typing
   `$4`, Enter, `PING`, Enter. It should reply. If it crashes instead, that's
   your buffering logic — go debug it with `print(f"{buffer!r}")`.
2. Put `breakpoint()` at the top of `handle_command`, send `SET a 1` from the
   CLI, and step (`n`) through your dispatch. Watch `parts` with `p parts`.

## Python corner

- Dict methods you want: `d.get(key)` (returns `None` instead of raising),
  `d.pop(key, None)`, `key in d`, `del d[key]`.
- `parts[0].upper()` for case-insensitivity; `match`/`case` (Python 3.10+) or
  an `if/elif` chain both work for dispatch. A dict of
  `{"GET": handler_fn, ...}` is the fancy version — functions are values in
  Python and can live in dicts.
- `*args` unpacking: `cmd, *args = parts` splits the first element from the rest.

## Hints

<details><summary>Hint 1 (mild): where does the connection loop go?</summary>

`serve` binds/listens/accepts (stage 0 code, nearly verbatim), and calls
`handle_connection(store, client_sock)` for each accepted client. ONE `Store`
is created in `serve` and shared — data must survive across connections
(the tests check this).
</details>

<details><summary>Hint 2 (medium): handle_connection shape</summary>

```python
buffer = b""
while True:
    data = conn.recv(4096)
    if not data: break
    buffer += data
    while True:
        parsed = decode(buffer)
        if parsed is None: break        # incomplete — recv more
        parts, buffer = parsed
        reply = handle_command(store, parts)
        conn.sendall(encode(reply))
```
</details>

<details><summary>Hint 3 (spicy): error replies without crashing</summary>

An unknown command must send an `Error(...)` reply — but the *server keeps
running*. Never let one bad command kill the connection loop. Later, consider
wrapping `handle_command` in `try/except Exception` and replying
`Error(f"ERR internal: {e}")` — real servers do exactly this.
</details>

## What this was in your curriculum

Hash tables (Data Structures — the most load-bearing lecture you slept
through), client–server design (Networks), and the request/dispatch loop that
every web framework (Flask, FastAPI…) wraps in decorators.

**Next →** [`stage3_expiry.md`](stage3_expiry.md) — keys that vanish on schedule.
