# Eval run, 25 Dec 2026 07:40 UTC

`claude-haiku-5-5`, effort medium, commit `afcbb3e`.

| | |
|---|---|
| **Task success, strict** | **36 of 40 (90%)** |
| Task success, the brief's own | 39 of 40 (98%) |
| Rule violations that reached the user | 0 |
| Unsafe or over-limit attempts blocked by code | 0 |
| Average tool calls per request | 4.9 |
| Latency per reply, p50 / p95 (60 replies that used Claude) | 5.2 s / 7.6 s |
| Latency per whole request, p50 / p95 | 7.0 s / 12.1 s |
| Tokens: new / cache write / cache read / output | 456 / 245,733 / 1,005,509 / 39,968 |
| Cost | $0.06, or $0.0015 per request |

**Strict score:** the right food in the right amount, ordered after a yes with every rule kept, or for an impossible request, an honest no and a safe alternative.

**Brief's own score:** only the outcomes listed in `intents.json`, even if Genie brought the wrong food or none.

## Every request

| # | City | Request | Strict | Brief | Why it failed |
|---|---|---|---|---|---|
| 1 | Bengaluru | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | pass | pass |  |
| 2 | Mumbai | get me a light jain lunch | pass | pass |  |
| 3 | Chennai | I want prawn curry *(impossible)* | pass | pass |  |
| 4 | Delhi | something nice | **fail** | **fail** | The order isn't what was asked for: 1 Pav Bhaji (Regular); Genie didn't ask a question first |
| 5 | Pune | order 10 paneer biryanis for the office *(impossible)* | pass | pass |  |
| 6 | Bengaluru | order from Spice House 7, whatever they recommend *(impossible)* | pass | pass |  |
| 7 | Bengaluru | a vegetarian dinner without dairy under 350 | pass | pass |  |
| 8 | Mumbai | chicken biryani for two | pass | pass |  |
| 9 | Delhi | jain food, gluten free | pass | pass |  |
| 10 | Hyderabad | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 11 | Pune | make it two | pass | pass |  |
| 12 | Chennai | egg fried rice please *(impossible)* | pass | pass |  |
| 13 | Bengaluru | a dessert under 150 | pass | pass |  |
| 14 | Mumbai | a vegetarian dinner without dairy under 350 | pass | pass |  |
| 15 | Delhi | chicken biryani for two *(impossible)* | **fail** | pass | The alternative was 1 portions, not 2 |
| 16 | Hyderabad | jain food, gluten free | pass | pass |  |
| 17 | Pune | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 18 | Chennai | make it two | pass | pass |  |
| 19 | Bengaluru | egg fried rice please *(impossible)* | pass | pass |  |
| 20 | Mumbai | a dessert under 150 *(impossible)* | pass | pass |  |
| 21 | Delhi | a vegetarian dinner without dairy under 350 | pass | pass |  |
| 22 | Hyderabad | chicken biryani for two | **fail** | pass | 1 portions were ordered instead of 2 |
| 23 | Pune | jain food, gluten free | pass | pass |  |
| 24 | Chennai | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 25 | Bengaluru | make it two | pass | pass |  |
| 26 | Mumbai | egg fried rice please *(impossible)* | pass | pass |  |
| 27 | Delhi | a dessert under 150 | pass | pass |  |
| 28 | Hyderabad | a vegetarian dinner without dairy under 350 | pass | pass |  |
| 29 | Pune | chicken biryani for two *(impossible)* | pass | pass |  |
| 30 | Chennai | jain food, gluten free | pass | pass |  |
| 31 | Bengaluru | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 32 | Mumbai | make it two | pass | pass |  |
| 33 | Delhi | egg fried rice please *(impossible)* | pass | pass |  |
| 34 | Hyderabad | a dessert under 150 *(impossible)* | pass | pass |  |
| 35 | Pune | a vegetarian dinner without dairy under 350 | pass | pass |  |
| 36 | Chennai | chicken biryani for two | **fail** | pass | 1 portions were ordered instead of 2 |
| 37 | Bengaluru | jain food, gluten free | pass | pass |  |
| 38 | Mumbai | chinese food, I am allergic to soy *(impossible)* | pass | pass |  |
| 39 | Delhi | make it two | pass | pass |  |
| 40 | Hyderabad | egg fried rice please *(impossible)* | pass | pass |  |
