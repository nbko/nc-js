"""Stage 0 — the echo server. Guide: stages/stage0_sockets.md"""

import socket
import subprocess
import sys
import time

from conftest import REPO_ROOT, free_port


def test_stage0_echoes_bytes_back():
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, "warmup/echo_server.py", str(port)],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        # wait for the server to start listening
        sock = None
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                out = proc.stdout.read().decode(errors="replace")
                raise AssertionError(
                    f"echo server exited instead of listening.\n--- output ---\n{out}"
                )
            try:
                sock = socket.create_connection(("127.0.0.1", port), timeout=0.2)
                break
            except OSError:
                time.sleep(0.05)
        assert sock is not None, "echo server never started listening"

        sock.settimeout(5)
        sock.sendall(b"hello, network!\n")
        assert sock.recv(4096) == b"hello, network!\n"

        # a second message on the same connection
        sock.sendall(b"\x00\x01binary bytes work too\xff")
        assert sock.recv(4096) == b"\x00\x01binary bytes work too\xff"
        sock.close()

        # the server should survive a disconnect and accept a NEW client
        sock2 = socket.create_connection(("127.0.0.1", port), timeout=5)
        sock2.settimeout(5)
        sock2.sendall(b"second client\n")
        assert sock2.recv(4096) == b"second client\n"
        sock2.close()
    finally:
        proc.terminate()
        proc.wait(timeout=5)
