"""Stage 1 — the RESP protocol. Guide: stages/stage1_protocol.md

These are pure unit tests: no server, no sockets. Run just one with e.g.
    python -m pytest -k "stage1 and null" -v
"""

import pytest

from pykv.protocol import Error, ProtocolError, SimpleString, decode, encode

# ---------------------------------------------------------------- encode ----


def test_stage1_encode_simple_string():
    assert encode(SimpleString("OK")) == b"+OK\r\n"
    assert encode(SimpleString("PONG")) == b"+PONG\r\n"


def test_stage1_encode_error():
    assert encode(Error("ERR unknown command 'FOO'")) == b"-ERR unknown command 'FOO'\r\n"


def test_stage1_encode_integer():
    assert encode(0) == b":0\r\n"
    assert encode(42) == b":42\r\n"
    assert encode(-7) == b":-7\r\n"


def test_stage1_encode_bulk_string():
    assert encode("hello") == b"$5\r\nhello\r\n"
    assert encode("") == b"$0\r\n\r\n"


def test_stage1_encode_null():
    assert encode(None) == b"$-1\r\n"


def test_stage1_encode_array():
    assert encode(["GET", "foo"]) == b"*2\r\n$3\r\nGET\r\n$3\r\nfoo\r\n"
    assert encode([]) == b"*0\r\n"
    # arrays can hold mixed types, including nested arrays
    assert encode([1, "a", None]) == b"*3\r\n:1\r\n$1\r\na\r\n$-1\r\n"
    assert encode([["x"]]) == b"*1\r\n*1\r\n$1\r\nx\r\n"


def test_stage1_encode_subclass_check_order():
    # SimpleString IS a str — if you check isinstance(value, str) first,
    # SimpleString("OK") wrongly becomes a bulk string. Order your checks!
    values = [SimpleString("OK"), Error("ERR x"), "OK"]
    assert [encode(v) for v in values] == [b"+OK\r\n", b"-ERR x\r\n", b"$2\r\nOK\r\n"]


def test_stage1_encode_rejects_unknown_types():
    with pytest.raises(ProtocolError):
        encode(3.14)


# ---------------------------------------------------------------- decode ----


def test_stage1_decode_simple_string():
    assert decode(b"+OK\r\n") == ("OK", b"")


def test_stage1_decode_error_is_error_type():
    value, rest = decode(b"-ERR boom\r\n")
    assert value == "ERR boom"
    assert isinstance(value, Error)
    assert rest == b""


def test_stage1_decode_integer():
    assert decode(b":42\r\n") == (42, b"")
    assert decode(b":-7\r\n") == (-7, b"")


def test_stage1_decode_bulk_string():
    assert decode(b"$5\r\nhello\r\n") == ("hello", b"")
    assert decode(b"$0\r\n\r\n") == ("", b"")


def test_stage1_decode_null_bulk():
    value, rest = decode(b"$-1\r\n")
    assert value is None
    assert rest == b""


def test_stage1_decode_array():
    assert decode(b"*2\r\n$3\r\nGET\r\n$3\r\nfoo\r\n") == (["GET", "foo"], b"")
    assert decode(b"*0\r\n") == ([], b"")


def test_stage1_decode_nested_array():
    assert decode(b"*2\r\n*1\r\n:1\r\n$1\r\na\r\n") == ([[1], "a"], b"")


def test_stage1_decode_returns_leftover_bytes():
    # TCP glues messages together — decode must give back what it didn't use
    assert decode(b"+OK\r\n$3\r\nfoo\r\n") == ("OK", b"$3\r\nfoo\r\n")
    assert decode(b"$5\r\nhello\r\n:1\r\n") == ("hello", b":1\r\n")


def test_stage1_decode_incomplete_returns_none():
    # valid prefixes of a value — the caller should recv more and retry
    assert decode(b"") is None
    assert decode(b"+OK") is None                 # no \r\n yet
    assert decode(b"$5\r\nhel") is None           # bulk payload cut short
    assert decode(b"$5\r\nhello") is None         # missing trailing \r\n
    assert decode(b"*2\r\n$3\r\nGET\r\n") is None # array missing an element
    assert decode(b"*2\r\n$3\r\nGET\r\n$3\r\nfo") is None


def test_stage1_decode_bulk_binary_length_is_bytes_not_chars():
    # RESP lengths count BYTES; a multi-byte utf-8 char makes that visible
    payload = "héllo"  # é is 2 bytes in utf-8 → 6 bytes total
    raw = b"$6\r\n" + payload.encode() + b"\r\n"
    assert decode(raw) == (payload, b"")


def test_stage1_decode_rejects_garbage():
    with pytest.raises(ProtocolError):
        decode(b"?what\r\n")


def test_stage1_decode_rejects_bad_bulk_terminator():
    with pytest.raises(ProtocolError):
        decode(b"$5\r\nhelloXX")


def test_stage1_roundtrip():
    for value in ["hello", 42, None, ["SET", "k", "v"], [], [[1, 2], "x", None]]:
        assert decode(encode(value)) == (value, b"")
