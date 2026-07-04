"""Stage 4 — threads and atomicity. Guide: stages/stage4_concurrency.md"""

import threading

from conftest import ErrorReply

# ------------------------------------------------------------ concurrency ---


def test_stage4_two_clients_at_once(server):
    # With a one-client-at-a-time server (stage 2), client B's PING would hang
    # forever because the server is still stuck in client A's recv loop.
    a = server.client()
    b = server.client()
    assert a.command("PING") == "PONG"
    assert b.command("PING") == "PONG"   # ← hangs (then times out) if not threaded
    assert a.command("SET", "from-a", "1") == "OK"
    assert b.command("GET", "from-a") == "1"  # threads share the one Store


# -------------------------------------------------------------------- INCR ---


def test_stage4_incr_basics(client):
    assert client.command("INCR", "counter") == 1   # missing key counts as 0
    assert client.command("INCR", "counter") == 2
    assert client.command("GET", "counter") == "2"  # stored as a string


def test_stage4_incr_existing_integer(client):
    client.command("SET", "n", "41")
    assert client.command("INCR", "n") == 42


def test_stage4_incr_non_integer_is_error(client):
    client.command("SET", "word", "hello")
    reply = client.command("INCR", "word")
    assert isinstance(reply, ErrorReply)
    assert client.command("PING") == "PONG"


def test_stage4_concurrent_incrs_lose_no_writes(server):
    """8 threads x 250 INCRs — every single one must land. A non-atomic INCR
    can lose increments to interleaving. Note this test may pass even for a
    racy implementation (the window is tiny — see the stage 4 guide, which
    is exactly why races are dangerous); the demo in tools/race_demo.py plus
    the guide's Act II is where you actually SEE the bug."""
    n_threads, n_incrs = 8, 250
    errors = []

    def worker():
        try:
            c = server.client()
            for _ in range(n_incrs):
                c.command("INCR", "shared:counter")
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker) for _ in range(n_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"client threads hit errors: {errors[0]}"
    checker = server.client()
    assert checker.command("GET", "shared:counter") == str(n_threads * n_incrs)
