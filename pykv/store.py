"""Stages 2-4 — the storage engine. Pure data structures, no sockets.

Stage 2: set / get / delete / exists           (python -m pytest -k stage2)
Stage 3: ttl_ms support + lazy expiry + ttl()  (python -m pytest -k stage3)
Stage 4: incr() + a threading.Lock             (python -m pytest -k stage4)
"""

import threading
import time


class Store:
    """An in-memory key-value store. Keys and values are str.

    Stage 2: back it with a dict.
    Stage 3: track an absolute expiry deadline per key (time.monotonic-based);
             every read lazily evicts expired keys first.
    Stage 4: make every operation atomic with a threading.Lock.
    """

    def __init__(self) -> None:
        # TODO(stage 2): what state does the store need?
        raise NotImplementedError("stage 2: Store.__init__")

    def set(self, key: str, value: str, *, ttl_ms: int | None = None) -> None:
        """Store key=value. ttl_ms, if given, expires the key that many
        milliseconds from now. A plain set (ttl_ms=None) CLEARS any old TTL."""
        raise NotImplementedError("stage 2: Store.set")

    def get(self, key: str) -> str | None:
        """The value, or None if missing (or expired)."""
        raise NotImplementedError("stage 2: Store.get")

    def delete(self, *keys: str) -> int:
        """Delete the given keys; return how many actually existed."""
        raise NotImplementedError("stage 2: Store.delete")

    def exists(self, key: str) -> bool:
        raise NotImplementedError("stage 2: Store.exists")

    def ttl(self, key: str) -> int:
        """Remaining lifetime in whole seconds, rounded UP.

        -2 if the key doesn't exist; -1 if it exists but has no expiry.
        (Yes, those magic values are real Redis behavior.)
        """
        raise NotImplementedError("stage 3: Store.ttl")

    def incr(self, key: str) -> int:
        """Add 1 to the integer at key (missing key counts as 0); return the
        new value. Raise ValueError if the current value isn't an integer.

        Stage 4: this read-modify-write MUST be atomic — see the guide.
        """
        raise NotImplementedError("stage 4: Store.incr")
