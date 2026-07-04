# Stage 0 — Talk to your computer over the network (echo server)

**You build:** a server that accepts a network connection and repeats back
whatever you send it.
**File:** `warmup/echo_server.py`
**Tests:** `python -m pytest -k stage0`

## Why you care

Everything on the internet — every website, every API, every game server —
is at its core exactly this: a program sitting on a *port*, waiting for bytes
to arrive, and sending bytes back. Once you've written this ~25-line file,
"networking" stops being a mystery box.

## Concepts, only what you need

- **IP address** = which machine (`127.0.0.1` means "this machine", aka `localhost`).
- **Port** = which *program* on that machine (a number 1–65535). Your server
  will claim a port; clients connect to `ip:port`.
- **TCP** = the deal the operating system offers you: "give me bytes, and I'll
  deliver them to the other side, in order, or tell you the connection died."
  A **socket** is the Python object representing your end of that deal.
- **The server lifecycle** is always these four verbs:
  1. `bind` — claim an address+port
  2. `listen` — start accepting connection attempts
  3. `accept` — wait until a client connects; get a *new* socket for that client
  4. `recv`/`sendall` — exchange bytes with that client

## The task

Make `warmup/echo_server.py` work like this:

```bash
python warmup/echo_server.py 6399
```

…and in another terminal:

```bash
nc localhost 6399     # nc = "netcat", a raw TCP client
hello                 # you type this
hello                 # your server echoes it back
```

Spec (the tests check exactly this):
- Takes the port as a command-line argument.
- Echoes back every chunk of bytes it receives, unchanged.
- When the client disconnects (`recv` returns `b""` — empty bytes), your
  server closes that client's socket and goes back to `accept` the next client.

The starter file has the skeleton and pointers to the exact functions you need.

## Try it live

While your server runs, try:
- Connecting with `nc`, typing several lines.
- Disconnecting `nc` (Ctrl-C) and connecting again — does the server survive?
- Two `nc` windows at once. The second one hangs! Why? (You'll fix this
  properly in stage 4. For now just understand *why* it happens: your code is
  stuck in the `recv` loop of client #1.)

## Break it on purpose (debugging exercise)

1. Start the server, connect with `nc`, then start a **second** server on the
   same port. Read the error. That's `EADDRINUSE` — two programs can't claim
   the same port. Now you know what that error means forever.
2. Put `breakpoint()` right after `accept()`. Connect with `nc` and inspect:
   `p client_sock`, `p addr`. Type `c` to resume. (See `DEBUGGING.md`.)

## Python corner

- `sys.argv` is the list of command-line arguments; `sys.argv[1]` is a *string*,
  ports must be `int`.
- Sockets speak `bytes` (`b"hello"`), not `str` (`"hello"`). This distinction
  will matter constantly in stage 1.
- `while True:` + `break` is the idiomatic shape of a serve loop.

## Hints

<details><summary>Hint 1 (mild): which functions?</summary>

`socket.socket()`, then `.bind(("127.0.0.1", port))`, `.listen()`,
`.accept()`, and per-client `.recv(4096)` / `.sendall(data)`.
The Python docs page for `socket` has an echo server example — reading real
docs is a skill; go find it.
</details>

<details><summary>Hint 2 (medium): the shape of the code</summary>

Two nested loops: an outer `while True` that accepts clients, an inner
`while True` that `recv`s from the current client and echoes, breaking when
`recv` returns `b""`.
</details>

<details><summary>Hint 3 (spicy): near-complete skeleton</summary>

```python
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # lets you restart quickly
server.bind(("127.0.0.1", port))
server.listen()
while True:
    client, addr = server.accept()
    while True:
        data = client.recv(4096)
        if not data:
            break
        client.sendall(data)
    client.close()
```
</details>

## What this was in your curriculum

"Computer Networks, weeks 1–4": TCP/IP, the socket API, client–server
architecture. You just did the lab that makes the lectures make sense.

**Next →** [`stage1_protocol.md`](stage1_protocol.md), where raw bytes get structure.
