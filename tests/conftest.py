"""Shared test plumbing: spawn your server as a real subprocess and talk to it
over a real socket — the tests exercise your code end-to-end, exactly like a
real client would.

This file is complete; you don't need to touch it. But DO read it once you're
curious — it contains an independent little RESP client (so the tests don't
trust your protocol code to verify your protocol code).
"""

import os
import socket
import subprocess
import sys
import time

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class ErrorReply(str):
    """An error reply from the server (RESP '-...') as seen by the test client."""


class RespClient:
    """Minimal, independent RESP client used only by tests."""

    def __init__(self, port: int, timeout: float = 5.0):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.buf = b""

    def close(self) -> None:
        self.sock.close()

    def command(self, *parts):
        """Send a command as an array of bulk strings; return the decoded reply."""
        out = b"*%d\r\n" % len(parts)
        for p in parts:
            raw = str(p).encode()
            out += b"$%d\r\n%s\r\n" % (len(raw), raw)
        self.sock.sendall(out)
        return self._read_reply()

    def send_raw(self, data: bytes) -> None:
        self.sock.sendall(data)

    def _read_line(self) -> bytes:
        while b"\r\n" not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("server closed the connection")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\r\n", 1)
        return line

    def _read_exact(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("server closed the connection")
            self.buf += chunk
        data, self.buf = self.buf[:n], self.buf[n:]
        return data

    def _read_reply(self):
        line = self._read_line()
        kind, rest = line[:1], line[1:]
        if kind == b"+":
            return rest.decode()
        if kind == b"-":
            return ErrorReply(rest.decode())
        if kind == b":":
            return int(rest)
        if kind == b"$":
            n = int(rest)
            if n == -1:
                return None
            return self._read_exact(n + 2)[:-2].decode()
        if kind == b"*":
            n = int(rest)
            return [self._read_reply() for _ in range(n)]
        raise AssertionError(f"server sent bytes that are not valid RESP: {line!r}")


class ServerProc:
    """A pykv server running as a subprocess on a free port."""

    def __init__(self, extra_args=()):
        self.port = free_port()
        self.clients = []
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "pykv.server", "--port", str(self.port), *extra_args],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self._wait_until_up()

    def _wait_until_up(self, timeout: float = 5.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read().decode(errors="replace")
                raise RuntimeError(
                    f"server exited immediately (code {self.proc.returncode}).\n"
                    f"--- server output ---\n{out}"
                )
            try:
                socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close()
                return
            except OSError:
                time.sleep(0.05)
        self.stop()
        raise RuntimeError(f"server never started listening on port {self.port}")

    def client(self) -> RespClient:
        c = RespClient(self.port)
        self.clients.append(c)
        return c

    def stop(self) -> None:
        for c in self.clients:
            try:
                c.close()
            except OSError:
                pass
        self.clients = []
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()


@pytest.fixture
def make_server():
    """Factory: spawn servers with custom args (used by stage 5 for --aof)."""
    servers = []

    def _make(*extra_args) -> ServerProc:
        s = ServerProc(extra_args)
        servers.append(s)
        return s

    yield _make
    for s in servers:
        s.stop()


@pytest.fixture
def server(make_server) -> ServerProc:
    return make_server()


@pytest.fixture
def client(server) -> RespClient:
    return server.client()
