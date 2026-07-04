"""Stage 2 — the key-value server. Guide: stages/stage2_commands.md

Two layers, tested separately:
  1. Store — pure data structure, no network
  2. the real server over a real socket (fixtures in conftest.py)
"""

from conftest import ErrorReply
from pykv.store import Store

# ----------------------------------------------------------- Store (unit) ---


def test_stage2_store_set_get():
    s = Store()
    s.set("name", "sole")
    assert s.get("name") == "sole"


def test_stage2_store_get_missing_is_none():
    assert Store().get("nope") is None


def test_stage2_store_overwrite():
    s = Store()
    s.set("k", "one")
    s.set("k", "two")
    assert s.get("k") == "two"


def test_stage2_store_delete_returns_count():
    s = Store()
    s.set("a", "1")
    s.set("b", "2")
    assert s.delete("a", "b", "ghost") == 2
    assert s.get("a") is None


def test_stage2_store_exists():
    s = Store()
    assert s.exists("k") is False
    s.set("k", "v")
    assert s.exists("k") is True


# ------------------------------------------------------- server (end-to-end) ---


def test_stage2_ping(client):
    assert client.command("PING") == "PONG"


def test_stage2_commands_are_case_insensitive(client):
    assert client.command("ping") == "PONG"


def test_stage2_echo(client):
    assert client.command("ECHO", "hello world") == "hello world"


def test_stage2_set_get(client):
    assert client.command("SET", "name", "sole") == "OK"
    assert client.command("GET", "name") == "sole"


def test_stage2_get_missing_returns_null(client):
    assert client.command("GET", "never-set") is None


def test_stage2_del_and_exists(client):
    client.command("SET", "a", "1")
    client.command("SET", "b", "2")
    assert client.command("EXISTS", "a") == 1
    assert client.command("DEL", "a", "b", "ghost") == 2
    assert client.command("EXISTS", "a") == 0
    assert client.command("GET", "a") is None


def test_stage2_unknown_command_is_error_not_crash(client):
    reply = client.command("FLYTOTHEMOON")
    assert isinstance(reply, ErrorReply)
    assert "unknown" in reply.lower()
    # and the connection must still work afterwards
    assert client.command("PING") == "PONG"


def test_stage2_wrong_arg_count_is_error(client):
    reply = client.command("SET", "only-a-key")
    assert isinstance(reply, ErrorReply)
    assert client.command("PING") == "PONG"


def test_stage2_many_commands_one_connection(client):
    for i in range(50):
        assert client.command("SET", f"k{i}", f"v{i}") == "OK"
    for i in range(50):
        assert client.command("GET", f"k{i}") == f"v{i}"


def test_stage2_data_survives_across_connections(server):
    c1 = server.client()
    c1.command("SET", "shared", "yes")
    c1.close()
    c2 = server.client()
    assert c2.command("GET", "shared") == "yes"


def test_stage2_partial_command_then_rest(client):
    # send half a command, then the other half — the buffering dance
    whole = b"*1\r\n$4\r\nPING\r\n"
    client.send_raw(whole[:7])
    import time
    time.sleep(0.1)  # let the server recv the fragment on its own
    client.send_raw(whole[7:])
    assert client._read_reply() == "PONG"


def test_stage2_two_commands_in_one_packet(client):
    # TCP can also glue commands together — both must get replies
    client.send_raw(b"*1\r\n$4\r\nPING\r\n*2\r\n$4\r\nECHO\r\n$2\r\nhi\r\n")
    assert client._read_reply() == "PONG"
    assert client._read_reply() == "hi"
