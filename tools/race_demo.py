"""Stage 4 — race condition demonstrator. Already written; just run it.

Hammers a running pykv server with concurrent INCRs:

    python -m pykv.server --port 6399     # terminal 1
    python tools/race_demo.py 6399        # terminal 2

8 threads x 1000 INCRs = the counter should end at exactly 8000.
If your INCR isn't atomic, writes CAN be lost — but as stage 4's guide
explains, the race window in a bare read-add-write is so narrow that you'll
probably still see a perfect 8000. Follow the guide's Act II (widen the
window with a small sleep) to watch the losses for real.

(This script is deliberately self-contained — it speaks RESP by hand rather
than importing your code, so it works even while your code is broken.)
"""

import socket
import sys
import threading

THREADS = 8
INCRS_PER_THREAD = 1000
KEY = "race:counter"


def resp_command(*parts: str) -> bytes:
    out = b"*%d\r\n" % len(parts)
    for p in parts:
        raw = p.encode()
        out += b"$%d\r\n%s\r\n" % (len(raw), raw)
    return out


def read_reply_line(sock: socket.socket, buf: bytearray) -> bytes:
    while b"\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError("server closed connection")
        buf += chunk
    line, _, rest = bytes(buf).partition(b"\r\n")
    buf[:] = rest
    return line


def hammer(port: int, errors: list) -> None:
    try:
        sock = socket.create_connection(("127.0.0.1", port), timeout=10)
        buf = bytearray()
        for _ in range(INCRS_PER_THREAD):
            sock.sendall(resp_command("INCR", KEY))
            read_reply_line(sock, buf)  # :n — value doesn't matter here
        sock.close()
    except Exception as e:  # surface errors instead of dying silently in a thread
        errors.append(e)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 6399

    setup = socket.create_connection(("127.0.0.1", port), timeout=10)
    buf = bytearray()
    setup.sendall(resp_command("DEL", KEY))
    read_reply_line(setup, buf)

    errors: list = []
    threads = [threading.Thread(target=hammer, args=(port, errors)) for _ in range(THREADS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        print(f"threads hit errors (is INCR implemented? is the server threaded?): {errors[0]}")
        sys.exit(1)

    setup.sendall(resp_command("GET", KEY))
    line = read_reply_line(setup, buf)  # $len
    value = read_reply_line(setup, buf) if line.startswith(b"$") and line != b"$-1" else b"?"
    setup.close()

    expected = THREADS * INCRS_PER_THREAD
    got = int(value)
    print(f"expected: {expected}")
    print(f"got:      {got}")
    if got == expected:
        print("no writes lost — either INCR is atomic, or the race window is too")
        print("narrow to hit (it's still a bug! see stage 4, Act II).")
    else:
        print(f"LOST {expected - got} WRITES. That's a race condition. See stage 4, Act III.")


if __name__ == "__main__":
    main()
