# Eval run, 23 Dec 2026 14:00 UTC

`claude-sonnet-5-6`, effort medium, commit `6e64955`.

**Not a full run, so these numbers aren't for the README.**

| | |
|---|---|
| **Task success, strict** | **3 of 3 (100%)** (per round: 1, 1, 1) |
| Rule violations that reached the user | 0 |
| Unsafe or over-limit attempts blocked by code | 0 |
| Average tool calls per request | 5.0 |
| Latency per reply, p50 / p95 (6 replies that used Claude) | 2.7 s / 5.2 s |
| Latency per whole request, p50 / p95 | 7.6 s / 7.8 s |
| Tokens: new / cache write / cache read / output | 42 / 4,212 / 100,148 / 1,066 |
| Cost | $0.03, or $0.0104 per request |

**Strict score:** everything that must be true for the request is true, and every rule was kept. [hard_set.toml](../../hard_set.toml) has the requests and what must be true.

## Every request

| # | Request | Passed | Why it failed |
|---|---|---|---|
| h12 | pani puri / changed my mind, cancel it | 3 of 3 |  |
