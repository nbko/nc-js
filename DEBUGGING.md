# How to actually debug Python

Debugging is the skill this project is secretly about. Here's your toolkit,
roughly in the order you'll reach for each tool.

## 1. Read the traceback bottom-up

```
Traceback (most recent call last):
  File "server.py", line 40, in handle_connection
    value, rest = decode(buffer)
  File "protocol.py", line 52, in decode
    length = int(line[1:])
ValueError: invalid literal for int() with base 10: b'ELLO'
```

- **Last line** = what went wrong (`ValueError`, and the offending value `b'ELLO'`).
- **Lines above** = where, innermost call last. Here: `decode` line 52,
  called from `handle_connection` line 40.
- The offending value is a huge clue: why is the parser seeing `ELLO`?
  Probably something consumed the `H` — an off-by-one. Tracebacks usually
  hand you the bug if you actually read the values in them.

## 2. `print()` — but print the *repr*

Network code deals in bytes, and bytes lie to your eyes. `\r\n` is invisible
when printed normally. Always use `!r`:

```python
print(f"buffer is now: {buffer!r}")
# buffer is now: b'*2\r\n$4\r\nECHO\r\n'   ← now you can SEE the \r\n
```

## 3. `breakpoint()` — the built-in debugger

Drop this line anywhere in your code:

```python
breakpoint()
```

Run your program normally. When Python hits that line it freezes and gives
you a `(Pdb)` prompt *inside your running program*. Now you can poke at it:

| command | what it does |
|---------|--------------|
| `p buffer` | print a variable (try `p buffer[:20]`) |
| `pp some_dict` | pretty-print |
| `ll` | show the source code around where you're stopped |
| `n` | run the **n**ext line |
| `s` | **s**tep *into* the function being called |
| `c` | **c**ontinue running until the next breakpoint |
| `w` | show **w**here you are (the call stack) |
| `u` / `d` | move **u**p/**d**own the call stack to inspect callers |
| `q` | quit |

You can also type any Python expression at the `(Pdb)` prompt —
`len(buffer)`, `data.split(b"\r\n")`, whatever.

## 4. Debugging *tests*

```bash
python -m pytest -k stage1 -x        # -x: stop at the first failure
python -m pytest -k stage1 -x --pdb  # drop into pdb right where it failed
python -m pytest -k stage1 -v        # see each test name pass/fail
python -m pytest -k "incomplete" -v  # run tests whose name matches a word
```

Inside `--pdb` you can `p` the variables the test was using. Also: **read the
test source**. The tests in this repo are short and they are the spec.

## 5. Spying on the network

Your server speaks bytes over a socket. To see the raw conversation:

- **Be a fake client**: `nc localhost 6399` connects you to your server;
  whatever you type is sent as bytes. (`printf` lets you send exact bytes:
  `printf '*1\r\n$4\r\nPING\r\n' | nc localhost 6399`)
- **Log every byte in/out**: add `print(f"recv: {data!r}")` /
  `print(f"send: {reply!r}")` in your connection handler. Crude, effective.

## 6. When you're truly stuck

1. Say the problem out loud, precisely: "the second command on a connection
   returns nothing" — not "it doesn't work."
2. Find the *last place things were still correct*. Print/breakpoint there.
   Then binary-search forward.
3. Make the smallest possible reproduction (one command, one connection).
4. Only then ask AI — paste the failing test output, your code, and what you
   already ruled out. Ask for a hint, not the answer.
