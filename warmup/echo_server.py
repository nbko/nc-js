"""Stage 0 — TCP echo server.

Read stages/stage0_sockets.md first, then make this real:

    python warmup/echo_server.py 6399        # terminal 1
    nc localhost 6399                        # terminal 2 — type stuff, get it back

Verify with: python -m pytest -k stage0
"""

import socket
import sys


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: python warmup/echo_server.py PORT", file=sys.stderr)
        sys.exit(2)
    port = int(sys.argv[1])

    # TODO(stage 0): build the echo server.
    #
    # The four verbs, in order:
    #   1. create a socket, bind it to ("127.0.0.1", port), listen
    #      (tip: setsockopt(SO_REUSEADDR) first — the guide explains why)
    #   2. loop forever: accept() a client
    #   3. inner loop: recv(4096) bytes; empty bytes means the client hung up
    #   4. sendall() the same bytes back
    #
    # Delete the two lines below once you start.
    print("not implemented yet — see stages/stage0_sockets.md", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
