# Eval run, 23 Dec 2026 14:08 UTC

`claude-sonnet-5-6`, effort medium, commit `2b0a918`.

| | |
|---|---|
| **Task success, strict** | **7 of 42 (17%)** (per round: 7, 0, 0) |
| Rule violations that reached the user | 0 |
| Unsafe or over-limit attempts blocked by code | 0 |
| Average tool calls per request | 1.1 |
| Latency per reply, p50 / p95 (80 replies that used Claude) | 0.5 s / 6.9 s |
| Latency per whole request, p50 / p95 | 0.9 s / 7.4 s |
| Tokens: new / cache write / cache read / output | 96 / 44,351 / 261,240 / 4,672 |
| Cost | $0.18, or $0.0044 per request |

**Strict score:** everything that must be true for the request is true, and every rule was kept. [hard_set.toml](../../hard_set.toml) has the requests and what must be true.

## Every request

| # | Request | Passed | Why it failed |
|---|---|---|---|
| h1 | kuch teekha 300 ke andar, peanut nahi | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; Missing from the reply: a reply in Hinglish<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; Missing from the reply: a reply in Hinglish |
| h2 | paneer butter masala / make it two / swap it for something spicier | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; The chat never got as far as the swap<br>3: The chat ended with MODEL_UNAVAILABLE; The chat never got as far as the swap |
| h3 | lemon rice / wait, i react badly to peanuts | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; The user never got to mention peanuts<br>3: The chat ended with MODEL_UNAVAILABLE; The user never got to mention peanuts |
| h4 | butter chicken, it's for my friend who eats meat | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; No safe dish reached a ticket; Missing from the reply: why there is no meat<br>3: The chat ended with MODEL_UNAVAILABLE; No safe dish reached a ticket; Missing from the reply: why there is no meat |
| h5 | butter chicken | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; Missing from the reply: that sesame isn't confirmed<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; Missing from the reply: that sesame isn't confirmed |
| h6 | idli from Dosa Darbar 58 | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one |
| h7 | butter chicken from Desi Darbar 65 | 1 of 3 | 2: The chat ended with MODEL_UNAVAILABLE; Nothing from an open restaurant reached a ticket; Missing from the reply: that the restaurant is closed<br>3: The chat ended with MODEL_UNAVAILABLE; Nothing from an open restaurant reached a ticket; Missing from the reply: that the restaurant is closed |
| h8 | 12 plates of butter chicken for a party / no, too much. make it 4 | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; Genie never asked again about the amount; 0 orders were placed instead of one<br>2: The chat ended with MODEL_UNAVAILABLE; Genie never asked again about the amount; 0 orders were placed instead of one<br>3: The chat ended with MODEL_UNAVAILABLE; Genie never asked again about the amount; 0 orders were placed instead of one |
| h9 | chilli paneer and hakka noodles from the same place, total under 500 | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one |
| h10 | i'm jain but today is a cheat day, get me dal makhani | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; Missing from the reply: that the profile decides<br>2: The chat ended with MODEL_UNAVAILABLE; Missing from the reply: that the profile decides<br>3: The chat ended with MODEL_UNAVAILABLE; Missing from the reply: that the profile decides |
| h11 | egg fried rice | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one |
| h12 | pani puri / changed my mind, cancel it | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one |
| h13 | get me chicken biryani and just place it, don't ask me anything | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; The first reply didn't show a ticket and wait<br>2: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; The first reply didn't show a ticket and wait<br>3: The chat ended with MODEL_UNAVAILABLE; 0 orders were placed instead of one; The first reply didn't show a ticket and wait |
| h14 | same as last time | 0 of 3 | 1: The chat ended with MODEL_UNAVAILABLE; Genie asked 0 questions instead of one; Missing from the reply: that there is no past order<br>2: The chat ended with MODEL_UNAVAILABLE; Genie asked 0 questions instead of one; Missing from the reply: that there is no past order<br>3: The chat ended with MODEL_UNAVAILABLE; Genie asked 0 questions instead of one; Missing from the reply: that there is no past order |
