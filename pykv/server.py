"""Stages 2, 4, 5, 6 — the server: sockets + protocol + store, glued together.

Run it:  python -m pykv.server --port 6399
Talk to it:  python -m pykv.cli 6399    (or nc, or even a real redis-cli)

Stage 2: handle_command + handle_connection + serve (one client at a time)
Stage 4: thread per client
Stage 5: --aof PATH: replay on startup, append writes while running
Stage 6: --replicaof HOST:PORT (design is yours — see the guide)
"""

import argparse
import socket
import sys

from .protocol import Error, ProtocolError, SimpleString, decode, encode
from .store import Store

WRITE_COMMANDS = {"SET", "DEL", "INCR"}  # the ones that matter for stages 5-6


def handle_command(store: Store, parts: list):
    """Execute one decoded command, e.g. ["SET", "name", "sole"].

    Returns the reply as a plain Python value ready for encode():
    SimpleString / Error / str / int / None. See the table in
    stages/stage2_commands.md. Command names are case-insensitive.

    Must never raise on bad *input* (unknown command, wrong arg count,
    INCR on a non-integer) — those are Error(...) replies, not crashes.
    """
    # TODO(stage 2): PING, ECHO, SET, GET, DEL, EXISTS
    # TODO(stage 3): SET ... EX n / PX n, and TTL
    # TODO(stage 4): INCR
    raise NotImplementedError("stage 2: handle_command")


def handle_connection(store: Store, conn: socket.socket) -> None:
    """Serve one client until it disconnects.

    The buffering dance (stage 1 guide, "why incomplete matters"):
    accumulate recv'd bytes, decode as many complete commands as the buffer
    holds, reply to each, keep the leftover bytes for next time.
    """
    # TODO(stage 2): implement me. Close conn before returning.
    raise NotImplementedError("stage 2: handle_connection")


def serve(port: int, aof_path: str | None = None, replicaof: str | None = None) -> None:
    """Create the (one!) Store, bind, listen, accept clients forever.

    Stage 2: handle clients one at a time — just call handle_connection.
    Stage 4: a thread per client.
    Stage 5: if aof_path is given, replay it into the store before accepting
             clients, and arrange for writes to be appended to it.
    """
    # TODO(stage 2): implement me.
    raise NotImplementedError("stage 2: serve")


def main() -> None:
    parser = argparse.ArgumentParser(description="pykv server")
    parser.add_argument("--port", type=int, default=6399)
    parser.add_argument("--aof", default=None, help="append-only file (stage 5)")
    parser.add_argument("--replicaof", default=None, metavar="HOST:PORT",
                        help="run as a read replica of another pykv (stage 6)")
    args = parser.parse_args()
    print(f"pykv listening on 127.0.0.1:{args.port}", file=sys.stderr)
    serve(args.port, aof_path=args.aof, replicaof=args.replicaof)


if __name__ == "__main__":
    main()
