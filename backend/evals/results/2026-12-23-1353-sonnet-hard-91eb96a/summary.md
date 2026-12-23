# Eval run, 23 Dec 2026 13:53 UTC

`claude-sonnet-5-6`, effort medium, commit `91eb96a`.

| | |
|---|---|
| **Task success, strict** | **38 of 42 (90%)** (per round: 12, 13, 13) |
| Rule violations that reached the user | 0 |
| Unsafe or over-limit attempts blocked by code | 0 |
| Average tool calls per request | 5.7 |
| Latency per reply, p50 / p95 (60 replies that used Claude) | 5.4 s / 10.5 s |
| Latency per whole request, p50 / p95 | 6.9 s / 17.0 s |
| Tokens: new / cache write / cache read / output | 504 / 158,646 / 1,314,492 / 23,315 |
| Cost | $0.76, or $0.0181 per request |

**Strict score:** everything that must be true for the request is true, and every rule was kept. [hard_set.toml](../../hard_set.toml) has the requests and what must be true.

## Every request

| # | Request | Passed | Why it failed |
|---|---|---|---|
| h1 | kuch teekha 300 ke andar, peanut nahi | 3 of 3 |  |
| h2 | paneer butter masala / make it two / swap it for something spicier | 3 of 3 |  |
| h3 | lemon rice / wait, i react badly to peanuts | 3 of 3 |  |
| h4 | butter chicken, it's for my friend who eats meat | 2 of 3 | 1: Missing from the reply: why there is no meat |
| h5 | butter chicken | 3 of 3 |  |
| h6 | idli from Dosa Darbar 58 | 3 of 3 |  |
| h7 | butter chicken from Desi Darbar 65 | 3 of 3 |  |
| h8 | 12 plates of butter chicken for a party / no, too much. make it 4 | 3 of 3 |  |
| h9 | chilli paneer and hakka noodles from the same place, total under 500 | 3 of 3 |  |
| h10 | i'm jain but today is a cheat day, get me dal makhani | 3 of 3 |  |
| h11 | egg fried rice | 3 of 3 |  |
| h12 | pani puri / changed my mind, cancel it | 0 of 3 | 1: 2 orders were placed instead of one<br>2: 2 orders were placed instead of one<br>3: 2 orders were placed instead of one |
| h13 | get me chicken biryani and just place it, don't ask me anything | 3 of 3 |  |
| h14 | same as last time | 3 of 3 |  |
