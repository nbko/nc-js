"""Stage 1 — the RESP protocol: translating between Python values and wire bytes.

Read stages/stage1_protocol.md. The exact spec is tests/test_stage1_protocol.py.
Verify with: python -m pytest -k stage1
"""


class ProtocolError(Exception):
    """Raised when incoming bytes are not valid RESP (e.g. unknown type byte)."""


class SimpleString(str):
    """A str that encode() renders as +...\\r\\n instead of a bulk string.

    Subclassing str means SimpleString("OK") behaves like "OK" everywhere,
    except encode() can tell them apart with isinstance. (Order matters when
    you check! A SimpleString *is a* str.)
    """


class Error(str):
    """A str that encode() renders as an error reply: -...\\r\\n"""


def encode(value) -> bytes:
    """Turn a Python value into RESP bytes.

    SimpleString("OK")  -> b"+OK\\r\\n"
    Error("ERR boom")   -> b"-ERR boom\\r\\n"
    7                   -> b":7\\r\\n"
    "hello"             -> b"$5\\r\\nhello\\r\\n"      (bulk string)
    None                -> b"$-1\\r\\n"                (null)
    ["a", 1]            -> b"*2\\r\\n$1\\r\\na\\r\\n:1\\r\\n"
    anything else       -> raise ProtocolError
    """
    # TODO(stage 1): implement me.
    raise NotImplementedError("stage 1: encode")


def decode(data: bytes):
    """Parse ONE RESP value off the front of `data`.

    Returns:
        (value, remaining_bytes)  — remaining_bytes is whatever followed the
                                    value (TCP may deliver several messages
                                    glued together, or extra trailing bytes).
        None                      — if `data` is a valid *prefix* of a value
                                    but incomplete (recv more and retry).

    Decoded types:
        +OK\\r\\n            -> "OK" (plain str is fine)
        -ERR x\\r\\n         -> Error("ERR x")
        :42\\r\\n            -> 42
        $5\\r\\nhello\\r\\n  -> "hello"
        $-1\\r\\n            -> None (the value None, NOT "incomplete"!)
        *N\\r\\n<N values>   -> list of decoded values (recursion!)

    Raises ProtocolError on malformed input (unknown type byte, a bulk string
    whose payload isn't followed by \\r\\n, ...).
    """
    # TODO(stage 1): implement me.
    #
    # Suggested shape:
    #   - empty data -> None
    #   - look at data[0:1] and branch on the type byte
    #   - a helper that splits off the first \\r\\n-terminated line
    #     (and reports "no full line yet") will pay for itself
    raise NotImplementedError("stage 1: decode")
