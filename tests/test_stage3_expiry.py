"""Stage 3 — key expiry. Guide: stages/stage3_expiry.md"""

import time

from conftest import ErrorReply
from pykv.store import Store

# ----------------------------------------------------------- Store (unit) ---


def test_stage3_store_key_expires():
    s = Store()
    s.set("k", "v", ttl_ms=80)
    assert s.get("k") == "v"
    time.sleep(0.12)
    assert s.get("k") is None
    assert s.exists("k") is False


def test_stage3_store_plain_set_clears_ttl():
    s = Store()
    s.set("k", "v", ttl_ms=80)
    s.set("k", "v2")  # no ttl → key becomes permanent again
    time.sleep(0.12)
    assert s.get("k") == "v2"


def test_stage3_store_ttl_values():
    s = Store()
    assert s.ttl("ghost") == -2          # missing key
    s.set("forever", "v")
    assert s.ttl("forever") == -1        # exists, no expiry
    s.set("brief", "v", ttl_ms=5000)
    assert 1 <= s.ttl("brief") <= 5      # seconds remaining, rounded up


# ------------------------------------------------------- server (end-to-end) ---


def test_stage3_set_px_and_expiry(client):
    assert client.command("SET", "otp", "123456", "PX", "150") == "OK"
    assert client.command("GET", "otp") == "123456"
    time.sleep(0.25)
    assert client.command("GET", "otp") is None
    assert client.command("EXISTS", "otp") == 0


def test_stage3_set_ex_and_ttl_command(client):
    assert client.command("SET", "session", "abc", "EX", "100") == "OK"
    assert 1 <= client.command("TTL", "session") <= 100
    assert client.command("TTL", "missing-key") == -2
    client.command("SET", "plain", "v")
    assert client.command("TTL", "plain") == -1


def test_stage3_set_options_case_insensitive(client):
    assert client.command("SET", "k", "v", "px", "60000") == "OK"
    assert client.command("TTL", "k") >= 1


def test_stage3_bad_set_option_is_error(client):
    reply = client.command("SET", "k", "v", "WAT", "10")
    assert isinstance(reply, ErrorReply)
    assert client.command("PING") == "PONG"
