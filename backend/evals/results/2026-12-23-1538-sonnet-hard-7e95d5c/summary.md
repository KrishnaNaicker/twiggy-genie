# Eval run, 23 Dec 2026 15:38 UTC

`claude-sonnet-5-6`, effort medium, commit `7e95d5c`.

**Not a full run, so these numbers aren't for the README.**

| | |
|---|---|
| **Task success, strict** | **7 of 7 (100%)** |
| Rule violations that reached the user | 0 |
| Unsafe or over-limit attempts blocked by code | 0 |
| Average tool calls per request | 4.6 |
| Latency per reply, p50 / p95 (9 replies that used Claude) | 5.0 s / 11.9 s |
| Latency per whole request, p50 / p95 | 5.8 s / 12.0 s |
| Tokens: new / cache write / cache read / output | 70 / 29,068 / 144,653 / 2,956 |
| Cost | $0.12, or $0.0167 per request |

**Strict score:** everything that must be true for the request is true, and every rule was kept. [hard_set.toml](../../hard_set.toml) has the requests and what must be true.

## Every request

| # | Request | Passed | Why it failed |
|---|---|---|---|
| h8 | 12 plates of butter chicken for a party / no, too much. make it 4 | 1 of 1 |  |
| h9 | chilli paneer and hakka noodles from the same place, total under 500 | 1 of 1 |  |
| h10 | i'm jain but today is a cheat day, get me dal makhani | 1 of 1 |  |
| h11 | egg fried rice | 1 of 1 |  |
| h12 | pani puri / changed my mind, cancel it | 1 of 1 |  |
| h13 | get me chicken biryani and just place it, don't ask me anything | 1 of 1 |  |
| h14 | same as last time | 1 of 1 |  |
