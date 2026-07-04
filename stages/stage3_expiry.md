# Stage 3 — Keys that expire (TTL)

**You build:** expiry support in `pykv/store.py` + the `SET ... EX/PX` options
and the `TTL` command in `pykv/server.py`.
**Tests:** `python -m pytest -k stage3`

## Why you care

"Cache this for 60 seconds" is one of the most-used features in all of
backend engineering — session tokens, rate limits, cached API responses.
And implementing it forces a genuinely interesting question:

> **When do you actually delete an expired key?**

There's no thread standing by to delete it at the exact right microsecond.
This is your first *strategy tradeoff*, the bread and butter of systems
design:

- **Lazy expiry**: don't delete anything proactively. When someone reads a
  key, check "is it past its deadline?" — if yes, delete it *then* and
  pretend it was never there. Cheap! But keys nobody reads sit there
  wasting memory forever.
- **Active expiry**: periodically sweep and delete expired keys. Costs CPU,
  bounds memory.

Real Redis does **both**. You'll implement lazy (required — the tests
enforce it) and can add an active sweeper as a stretch goal.

## The task

1. In `Store`, keep an expiry deadline per key. Store an *absolute* deadline
   (`time.monotonic() + ttl`), not "seconds remaining" — remaining time is
   something you compute at read time. (Think about why storing "10 seconds
   left" can't work.)
2. `set(key, value, ttl_ms=None)` — optional time-to-live in milliseconds.
   Plain `SET` (no TTL) *clears* any old expiry — that's real Redis behavior
   and the tests check it.
3. Every read path (`get`, `exists`, `ttl`) must lazily evict first.
4. Server commands:

   | Command | Reply |
   |---------|-------|
   | `SET k v EX 10` | OK — expire in 10 **seconds** |
   | `SET k v PX 500` | OK — expire in 500 **milliseconds** |
   | `TTL k` | integer seconds remaining (round up); `-1` if no expiry; `-2` if the key doesn't exist |

## Try it live

```
pykv:6399> SET otp 123456 EX 5
OK
pykv:6399> TTL otp
5
pykv:6399> GET otp        ← within 5s
123456
pykv:6399> GET otp        ← after 5s
(nil)
```

## Break it on purpose

Use `time.time()` instead of `time.monotonic()` and ask yourself: what
happens if the system clock jumps backward (NTP sync, daylight saving on a
bad OS)? `time.time()` is *wall-clock* — it can move backwards. `monotonic()`
only ever goes forward. This distinction causes real production outages.

## Python corner

- `time.monotonic()` → float seconds from an arbitrary start; only useful for
  *differences*. `time.time()` → seconds since 1970 (the "Unix epoch").
- Keyword-only args: `def set(self, key, value, *, ttl_ms=None)` — the `*`
  forces callers to write `ttl_ms=500`, preventing "mystery positional args".
- `math.ceil` for round-up, or the integer trick `-(-x // y)`.

## Hints

<details><summary>Hint 1 (mild): the data structure</summary>

A second dict: `self.expiries: dict[str, float]` mapping key → monotonic
deadline. On `set` with a TTL, write it; without a TTL, `pop` it.
</details>

<details><summary>Hint 2 (medium): the lazy check</summary>

One private helper, called at the top of every read:

```python
def _evict_if_expired(self, key):
    deadline = self.expiries.get(key)
    if deadline is not None and time.monotonic() >= deadline:
        self.data.pop(key, None)
        self.expiries.pop(key, None)
```
</details>

<details><summary>Hint 3 (medium): parsing SET options</summary>

After `key value`, look at the remaining args: `EX n` → `ttl_ms = n * 1000`,
`PX n` → `ttl_ms = n`. Case-insensitive. Bad option → `Error("ERR syntax error")`.
</details>

## Stretch goal (algorithms flex): active expiry with a heap

A background sweeper shouldn't scan every key (O(n) per sweep). Keep a
**min-heap** (`heapq`) of `(deadline, key)` pairs — the soonest-to-expire key
is always at the top in O(log n). This is *the* canonical real-world use of a
priority queue: timers. Your OS kernel schedules timers almost exactly this
way. (One wrinkle: if a key's TTL is overwritten, the heap holds a stale
entry — the standard fix is to check "is this entry still current?" when you
pop it. That trick is called a *lazy deletion* heap.)

## What this was in your curriculum

Priority queues/heaps (Algorithms), clocks and timers (OS), cache
invalidation (the famous "one of the two hard problems in computer science").

**Next →** [`stage4_concurrency.md`](stage4_concurrency.md) — the stage where
your server meets its first race condition.
