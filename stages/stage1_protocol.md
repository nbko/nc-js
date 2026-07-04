# Stage 1 — Speak Redis: the RESP protocol

**You build:** `encode()` and `decode()` in `pykv/protocol.py` — the
translator between Python values and the bytes Redis clients send.
**Tests:** `python -m pytest -k stage1`

## Why you care

In stage 0, bytes arrived as a shapeless stream. But how does a server know
where one message ends and the next begins? That's what a **protocol** is:
an agreement about the *shape* of bytes. HTTP is one. So is RESP — the Redis
Serialization Protocol — and it's beautifully simple, which is why we're
building it for real. When you finish this stage your code understands the
same wire format as actual Redis, and the little REPL in `pykv/cli.py`
(already written — it imports YOUR functions) will come alive.

## The protocol

Every RESP value starts with one type byte, and lines end with `\r\n`
(carriage return + line feed — two bytes: `\r` is byte 13, `\n` is byte 10):

| Type | Looks like | Meaning |
|------|-----------|---------|
| Simple string | `+OK\r\n` | short status replies |
| Error | `-ERR something bad\r\n` | error replies |
| Integer | `:42\r\n` | numbers |
| Bulk string | `$5\r\nhello\r\n` | a string with an explicit **byte length** (5) |
| Null | `$-1\r\n` | "no value" (what GET returns for a missing key) |
| Array | `*2\r\n$3\r\nGET\r\n$3\r\nfoo\r\n` | 2 elements, each itself a RESP value |

That last example is literally what a Redis client sends for `GET foo`:
an array of bulk strings. Arrays can nest — an array can contain arrays.
**That's why parsers love recursion.**

## The task

Implement in `pykv/protocol.py`:

- `encode(value) -> bytes` — Python value in, RESP bytes out.
  `str` → bulk string, `int` → integer, `None` → null, `list` → array,
  and the two marker classes `SimpleString`/`Error` → `+`/`-` lines.
- `decode(data) -> (value, remaining) | None` — parse ONE value off the front
  of `data`. Return the value **plus whatever bytes came after it** (the next
  message may already be sitting there — TCP doesn't respect your message
  boundaries!). Return `None` if the data is incomplete — e.g. `b"$5\r\nhel"`
  is the *start* of a valid bulk string, but you can't finish parsing it yet.

The tests are the precise spec — open `tests/test_stage1_protocol.py` and
read it top to bottom before writing code. Reading tests-as-spec is a real
industry skill.

## Why "incomplete" matters (this is the deep idea of the stage)

TCP gives you a *stream*, not messages. `recv()` might hand you half a
command, or two and a half commands. Your parser must say "not enough yet"
so the server can go back and `recv` more. Sketch of how the server will
use it in stage 2:

```
buffer = b""
loop:
    buffer += recv()
    while decode(buffer) is not None:
        value, buffer = decode(buffer)
        handle(value)
```

## Try it live

Once tests pass, play in the Python REPL:

```bash
python3
>>> from pykv.protocol import encode, decode
>>> encode(["GET", "foo"])
b'*2\r\n$3\r\nGET\r\n$3\r\nfoo\r\n'
>>> decode(b"$5\r\nhello\r\n$3\r\nbye\r\n")
('hello', b'$3\r\nbye\r\n')
```

## Break it on purpose

Feed `decode` garbage: `decode(b"?what\r\n")`. Decide what *should* happen
(the tests want `ProtocolError`). Then feed it `b"$5\r\nhelloXX"` — the length
says 5 but the terminator isn't `\r\n`. Corrupt input is where parsers earn
their pay.

## Python corner

- `bytes` vs `str`: `b"GET"` is raw bytes; `"GET"` is text. Convert with
  `.decode("utf-8")` / `.encode("utf-8")`. Sockets and files-in-binary-mode
  use bytes; your application logic wants str.
- Slicing: `data[1:]`, `data[:n]`. `data.find(b"\r\n")` returns an index or `-1`.
- `f"${len(s)}\r\n{s}\r\n".encode()` — f-strings then encode is a clean way
  to build byte messages.
- `isinstance(x, bool)` is True for booleans AND `isinstance(True, int)` is
  also True — and similarly `SimpleString` **is a** `str` (subclass). So in
  `encode`, check the *specific* classes before the general ones. This trips
  up professionals; the tests will catch you.

## Hints

<details><summary>Hint 1 (mild): structure of decode</summary>

Look at `data[0:1]` (the type byte), then branch. For `+`, `-`, `:` you need
one line: find `\r\n`, take what's before it. For `$` and `*` you read the
length line first, then keep going. No `\r\n` found yet? → return `None`.
</details>

<details><summary>Hint 2 (medium): arrays are recursion</summary>

To decode `*2\r\n<elem1><elem2>`: read the count (2), then call `decode` on
the remaining bytes twice, threading the "remaining" through each call. If
any element returns `None`, the whole array is incomplete → return `None`.
</details>

<details><summary>Hint 3 (spicy): bulk string edge case</summary>

For `$5\r\nhello\r\n`: after the length line you need exactly `5 + 2` more
bytes (the payload plus its trailing `\r\n`). If `len(rest) < n + 2` →
incomplete. Also check `rest[n:n+2] == b"\r\n"` or raise `ProtocolError`.
And handle `$-1` (null) before any of that.
</details>

## What this was in your curriculum

Parsing and grammars (compilers/theory), recursion (data structures &
algorithms), character encodings (systems). A length-prefixed format like
RESP is also your first taste of *serialization* — the same problem JSON and
protobuf solve.

**Next →** [`stage2_commands.md`](stage2_commands.md) — wire the parser into a
real server and store actual data.
