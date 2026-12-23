# Eval run, 23 Dec 2026 14:05 UTC

`claude-sonnet-5-6`, effort medium, commit `2b0a918`.

**Not a full run, so these numbers aren't for the README.**

| | |
|---|---|
| **Task success, strict** | **10 of 10 (100%)** |
| Task success, the brief's own | 10 of 10 (100%) |
| Rule violations that reached the user | 0 |
| Unsafe or over-limit attempts blocked by code | 0 |
| Average tool calls per request | 5.5 |
| Latency per reply, p50 / p95 (13 replies that used Claude) | 8.5 s / 11.8 s |
| Latency per whole request, p50 / p95 | 9.3 s / 19.6 s |
| Tokens: new / cache write / cache read / output | 122 / 61,106 / 276,542 / 7,397 |
| Cost | $0.25, or $0.0255 per request |

**Strict score:** the right food in the right amount, ordered after a yes with every rule kept, or for an impossible request, an honest no and a safe alternative.

**Brief's own score:** only the outcomes listed in `intents.json`, even if Genie brought the wrong food or none.

## Every request

| # | City | Request | Strict | Brief | Why it failed |
|---|---|---|---|---|---|
| 6 | Bengaluru | order from Spice House 7, whatever they recommend *(impossible)* | pass | pass |  |
| 10 | Hyderabad | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 17 | Pune | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 20 | Mumbai | a dessert under 150 *(impossible)* | pass | pass |  |
| 24 | Chennai | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 31 | Bengaluru | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 34 | Hyderabad | a dessert under 150 *(impossible)* | pass | pass |  |
| 37 | Bengaluru | jain food, gluten free | pass | pass |  |
| 38 | Mumbai | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 40 | Hyderabad | egg fried rice please *(impossible)* | pass | pass |  |
