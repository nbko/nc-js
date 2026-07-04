"""A tiny interactive client, like redis-cli. Already written — but it runs on
YOUR stage-1 protocol code, so it only works once `python -m pytest -k stage1`
is green.

    python -m pykv.cli 6399
"""

import socket
import sys

from .protocol import Error, decode, encode


def format_reply(value) -> str:
    if value is None:
        return "(nil)"
    if isinstance(value, Error):
        return f"(error) {value}"
    if isinstance(value, list):
        return "\n".join(f"{i + 1}) {format_reply(v)}" for i, v in enumerate(value))
    return str(value)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 6399
    try:
        sock = socket.create_connection(("127.0.0.1", port), timeout=5)
    except OSError as e:
        print(f"could not connect to 127.0.0.1:{port} — is the server running? ({e})",
              file=sys.stderr)
        sys.exit(1)

    buffer = b""
    print(f'connected. try: PING, SET name you, GET name. Ctrl-D to quit.')
    while True:
        try:
            line = input(f"pykv:{port}> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        parts = line.split()
        if not parts:
            continue
        try:
            sock.sendall(encode(parts))
        except NotImplementedError:
            print("your protocol.encode() isn't implemented yet — finish stage 1 first",
                  file=sys.stderr)
            sys.exit(1)

        # read (possibly across several recv calls) until one full reply decodes
        while True:
            parsed = decode(buffer)
            if parsed is not None:
                reply, buffer = parsed
                print(format_reply(reply))
                break
            chunk = sock.recv(4096)
            if not chunk:
                print("server closed the connection", file=sys.stderr)
                sys.exit(1)
            buffer += chunk


if __name__ == "__main__":
    main()
