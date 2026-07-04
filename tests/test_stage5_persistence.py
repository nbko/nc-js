"""Stage 5 — persistence (append-only file). Guide: stages/stage5_persistence.md

These tests kill your server with SIGTERM/SIGKILL and restart it — data must
come back from the AOF.
"""


def test_stage5_data_survives_restart(make_server, tmp_path):
    aof = str(tmp_path / "data.aof")

    s1 = make_server("--aof", aof)
    c = s1.client()
    assert c.command("SET", "name", "sole") == "OK"
    assert c.command("SET", "city", "tokyo") == "OK"
    assert c.command("DEL", "city") == 1
    assert c.command("INCR", "visits") == 1
    assert c.command("INCR", "visits") == 2
    s1.stop()

    s2 = make_server("--aof", aof)
    c2 = s2.client()
    assert c2.command("GET", "name") == "sole"
    assert c2.command("GET", "city") is None        # the DEL was replayed too
    assert c2.command("GET", "visits") == "2"
    assert c2.command("INCR", "visits") == 3        # and the log keeps working


def test_stage5_survives_kill_dash_nine(make_server, tmp_path):
    """kill -9 gives your process zero chance to clean up — this is what
    catches missing flush() calls (see the guide's buffering exercise)."""
    aof = str(tmp_path / "data.aof")

    s1 = make_server("--aof", aof)
    c = s1.client()
    assert c.command("SET", "important", "do-not-lose") == "OK"
    s1.proc.kill()  # SIGKILL, no cleanup
    s1.proc.wait()

    s2 = make_server("--aof", aof)
    assert s2.client().command("GET", "important") == "do-not-lose"


def test_stage5_reads_are_not_logged(make_server, tmp_path):
    aof = str(tmp_path / "data.aof")
    s1 = make_server("--aof", aof)
    c = s1.client()
    c.command("SET", "k", "v")
    for _ in range(500):
        c.command("GET", "k")
        c.command("PING")
    s1.stop()

    import os
    # 500 GETs + 500 PINGs must not have bloated the log — only the SET is in it
    assert os.path.getsize(aof) < 200


def test_stage5_no_aof_flag_still_works(server):
    # without --aof the server runs as before, just non-durable
    c = server.client()
    assert c.command("SET", "k", "v") == "OK"
    assert c.command("GET", "k") == "v"
