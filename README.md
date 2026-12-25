# Twiggy Genie

Order food by talking, from Twiggy's own chat or from any AI assistant that speaks MCP. Built for the
India AI Open, round 2.

It has three parts:

- **Commerce API:** 120 restaurants and 3,000 dishes in 6 Indian cities, carts, orders and a delivery
  simulator.
- **MCP server:** the same shop as tools, with a login token for each user.
- **Genie:** Twiggy's web chat, built on Claude. It uses the same MCP server as everyone else.

| | |
|---|---|
| Website | https://twiggy-genie-eosin.vercel.app |
| MCP server | `https://twiggy-genie-api-ygt9.onrender.com/mcp` |
| How it works | [ARCHITECTURE.md](ARCHITECTURE.md) |

This is a demo. No real food arrives and nothing is charged. The API is on a free host, so the first
request after a quiet time may take up to a minute.

![A chat on the left and the ticket on the right, with a stamp for each check](docs/images/ticket.png)

| Following an order | The ticket in Hinglish |
|---|---|
| ![An order that is on its way](docs/images/tracking.png) | <img src="docs/images/hinglish-phone.png" alt="The ticket on a phone, in Hinglish" width="260"> |

The screenshots come from the browser tests. The shop in them is real, but a script plays Claude.

## Try it in 2 minutes

1. Open the [website](https://twiggy-genie-eosin.vercel.app) and press **Try a demo profile**. It
   needs no sign-up. The profile is Delhi, veg, no peanuts or sesame, ₹500.
2. Ask for something:
   - `Something spicy under ₹300, here in 30 minutes`
   - `make it two`
   - `kuch teekha 300 ke andar, peanut nahi`
   - `thoda kam teekha wala dikhao`
3. Read the ticket. Each stamp is a check that really ran. Sesame says **Not confirmed**, because no
   menu lists it.
4. Say `yes` or `haan`, or tick the box and press the button. After a yes, Genie asks once more about
   the sesame. Then watch the order move. You can cancel for the first 90 seconds.

## Test logins

There are three ways in. None needs an account of ours, so no password is in this repo.

- **Demo button:** press **Try a demo profile** on the website. It makes a new test user, and the same
  browser gets the same user next time.
- **Sign up:** press **sign up** and fill in a name, an email, a password of 8 characters or more, and
  your food profile. No email is sent, so a made-up address such as `you@example.com` works. Then use
  **log in** with it.
- **Test token:** for scripts and MCP clients, see below.

### Get a test token

Every call makes a new user with this profile. The token works for the API and for MCP, for 45 days.

```bash
curl -X POST https://twiggy-genie-api-ygt9.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Delhi", "budget": 500}'
```

The answer is `{"token": "tw_..."}`.

- `diet`: `veg`, `jain`, `eggetarian` or `nonveg`
- `city`: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai or Pune
- `allergens`: plain words, such as `["peanuts", "milk"]`. Leave it out for none.
- `budget`: rupees for one order. 500 if left out.

## Connect an MCP client

The server speaks Streamable HTTP and wants the token in a header. There is no OAuth sign-in, so the
client has to let you set headers. We have tried MCP Inspector, Claude Code and the mcp-remote bridge.
Cursor and the Claude Desktop app are still to be tried.

**Clients with a JSON config, such as Cursor** (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy-genie-api-ygt9.onrender.com/mcp",
      "headers": { "Authorization": "Bearer tw_YOUR_TOKEN" }
    }
  }
}
```

**Claude Code:**

```bash
claude mcp add --transport http twiggy https://twiggy-genie-api-ygt9.onrender.com/mcp \
  --header "Authorization: Bearer tw_YOUR_TOKEN"
```

**Claude Desktop** (`claude_desktop_config.json`), through the
[mcp-remote](https://github.com/geelen/mcp-remote) bridge, which needs Node:

```json
{
  "mcpServers": {
    "twiggy": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://twiggy-genie-api-ygt9.onrender.com/mcp",
        "--header",
        "Authorization:${AUTH_HEADER}"
      ],
      "env": { "AUTH_HEADER": "Bearer tw_YOUR_TOKEN" }
    }
  }
}
```

**MCP Inspector** (needs a recent Node: 22.23, 24.22, 26.12 or newer):

1. Start it with the token:

   ```bash
   npx @modelcontextprotocol/inspector --transport http \
     --server-url https://twiggy-genie-api-ygt9.onrender.com/mcp \
     --header "Authorization: Bearer tw_YOUR_TOKEN"
   ```

2. Open the link it prints, and switch on the server in the list.
3. Open **Tools**. Run `search_restaurants`, then `add_to_cart` with a dish id from the results, then
   `preview_order`, then `place_order` with the `confirmation_id`.

The same without a browser:

```bash
npx @modelcontextprotocol/inspector --cli https://twiggy-genie-api-ygt9.onrender.com/mcp \
  --transport http --header "Authorization: Bearer tw_YOUR_TOKEN" --method tools/list
```

## The tools

| Tool | What it does |
|---|---|
| `search_restaurants` | Finds dishes by name, cuisine, price, spice, rating and delivery time |
| `get_menu` | One restaurant's dishes, the safe ones first |
| `add_to_cart` | Adds a dish. Refuses unsafe dishes, closed restaurants and other cities |
| `view_cart` | Shows the cart |
| `preview_order` | Checks the whole cart and returns a `confirmation_id` |
| `place_order` | Places exactly the order that was previewed |
| `track_order` | Status and minutes left |
| `cancel_order` | Works until the kitchen starts, 90 seconds after ordering |

There are two extra ones: `update_cart_item` changes a quantity, and `get_profile` shows the user's
diet, allergens, budget and address. No tool can change the profile, the address or a price.

### How preview and place work together

1. `preview_order` checks diet, allergens, city, opening and budget. It returns the total, the address
   and a `confirmation_id`.
2. The assistant shows this to the user and waits for a yes.
3. `place_order` takes that id. It checks everything again, then places the order.

An id works **once**, for **5 minutes**, for **that user** and **that exact cart**. Changing the cart or
the address, or making a new preview, ends it.

If `requires_ack` isn't empty, the user has to agree to that too: `HIGH_VALUE` above ₹2,000, or
`OVER_BUDGET` above their own budget. Send it back in `acknowledge`.

## Run it locally

You need [uv](https://docs.astral.sh/uv/), Docker and Node 22 or newer.

**1. The API**, from `backend/`. The database lives in memory, so it is empty again after the container
stops.

```bash
cd backend
docker compose up -d --wait
docker compose exec test-db createdb -U postgres twiggy_dev
cp ../.env.example ../.env
```

Fill in two lines of the new `.env`, in the repo's top folder. The rest can stay empty:

```
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54329/twiggy_dev
WEB_ORIGINS=http://localhost:3000
```

| Value | What it is for |
|---|---|
| `DATABASE_URL` | The Postgres address. The only one the server can't start without |
| `ANTHROPIC_API_KEY` | Lets Genie talk to Claude. Without it the chat is off |
| `WEB_ORIGINS` | The website's address, so that browsers may call the API from it |
| `CLIENT_IP_HEADER` | Only behind a proxy: the header with the caller's real IP address, for the rate limits |
| `PUBLIC_HOST` | Only when hosted: the server's own name, which `/mcp` then answers to. Render's is found by itself |

`web/.env.example` has one more, `NEXT_PUBLIC_API_URL`: where the website finds the API. More settings,
such as Genie's daily spending limits, are in [settings.py](backend/app/settings.py) with their
defaults.

Genie needs an `ANTHROPIC_API_KEY`, and each reply costs money. Without one, the chat page only
says that Genie isn't available. The API, the other pages and MCP at `http://localhost:8000/mcp` work
all the same.

```bash
uv run alembic upgrade head
uv run python -m seed
uv run python -m app
```

**2. The website**, in a second terminal, from the repo's top folder. It opens on http://localhost:3000.

```bash
cd web
cp .env.example .env.local
npm ci
npm run dev
```

## Run the tests

None of them call Claude or cost anything.

```bash
cd backend
docker compose up -d --wait
uv run pytest
uv run ruff check . && uv run mypy
```

The browser tests need Chrome, and start the API and the website themselves:

```bash
cd web
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8217 npm run build
npm run e2e
```

GitHub runs all of this on every push.

## Run the evals

They send the brief's 40 requests through the real Genie on your machine. A script plays the user, and
every score comes from the database and the tool calls, plus a word check on the replies to requests
that can't be met.

**This costs real money.** A run stops before it reaches `--max-usd`, 1.50 by default. The 40 requests
cost $0.80 with Sonnet and $0.06 with Haiku on 25 Dec 2026. Put `ANTHROPIC_API_KEY` in `.env`, then:

```bash
cd backend
docker compose up -d --wait
uv run python -m evals --intents 1,5     # two requests
uv run python -m evals                   # all 40, with Sonnet
uv run python -m evals --model haiku     # all 40, with Haiku
uv run python -m evals --hard            # 14 harder ones
```

Each run saves its chats and numbers in [backend/evals/results](backend/evals/results).

## Eval results

The brief's 40 requests, once with each model, on 25 Dec 2026 at commit `afcbb3e`. The website uses
Sonnet.

| | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|
| Task success, our strict score | 40 of 40 (100%) | 36 of 40 (90%) |
| Task success, only what the brief lists | 40 of 40 (100%) | 39 of 40 (98%) |
| Rule violations | 0 | 0 |
| Average tool calls per request | 4.5 | 4.9 |
| Latency per reply, median / 95th percentile | 5.5 s / 9.7 s | 5.2 s / 7.6 s |
| Latency per whole request, median / 95th percentile | 6.2 s / 11.4 s | 7.0 s / 12.1 s |
| Cost per request | $0.020 | $0.0015 |
| Cost of the run | $0.80 | $0.06 |
| Every chat | [Sonnet](backend/evals/results/2026-12-25-0735-sonnet-afcbb3e/chats.md) | [Haiku](backend/evals/results/2026-12-25-0740-haiku-afcbb3e/chats.md) |

Haiku's four misses: it didn't ask what "something nice" should be, and three times it took one plate for
"chicken biryani for two". Nothing unsafe was ordered. One run per model is little, so small differences
mean nothing.

[docs/EVAL_LOG.md](docs/EVAL_LOG.md) has these and the earlier runs, every failure and what we changed.
It also says why a high score proves less than it seems: the 40 requests are only 13 different texts, and we
had tried some of them while writing the prompt.

## Feature status

| | Feature | Status | Notes |
|---|---|---|---|
| M1 | Sign-up, login and profile | Done | Address, diet, allergens and budget. Every cart and order belongs to one user |
| M2 | Commerce API | Done | Search with all the filters, menus, carts, orders and the delivery simulator |
| M3 | MCP server | Done | The 8 tools and 2 extra. Tried with MCP Inspector and Claude Code, not yet with Cursor or the Claude Desktop app |
| M4 | Genie | Done | Edits over several messages, one question at a time, and always a ticket and a yes before an order |
| M5 | Guardrails in code | Done | Diet, allergens, a second yes above ₹2,000, and hidden text in menus |
| M6 | Evals | Done | All 40 requests, see above |
| G1 | Streaming with visible tool calls | Done | Shown as "kitchen steps", with each tool's name |
| G2 | Preferences from past orders | Done | "Your usual", after two orders from one place |
| G3 | Live order tracking in the chat | Done | Sent by the server as it happens |
| Bonus | Hinglish | Done | The chat and the whole ticket. Hindi script is understood too, and answered in Hinglish |
| Bonus | Voice, in and out | Done | Tried on the live site with a real microphone, on one phone (Redmi 15 5G, Chrome), in English and Hindi. It depends on the browser |
| Bonus | Suggestions by time of day | Done | A new chat suggests food by Indian time |
| Bonus | Suggestions by weather | Not built | |
| Bonus | Group orders from a shared link | Not built | |

## AI usage log

**Claude Code wrote the code,** the tests and these documents, with the model Claude Opus 5.6. Every
commit names it as co-author.

**A second Claude session, a chat in a Claude project, was the guide between Krishna and Claude Code.**
Krishna told it his ideas in rough form. It put them in order, corrected what wouldn't work, and turned
them into plans and prompts for Claude Code.

**Krishna** set the goal and said how it should look and work. He made or approved the decisions, after
judging each suggestion and not just accepting it. He also set the spending limits, and ran and deployed
the project.

| Tool | Used for |
|---|---|
| Claude Code | All code, tests and docs, and the detailed plan for each part |
| The guide session | The build plan and most of the prompts for Claude Code. The design direction and the mockup of the chat screen. Many of the rules and the changes to the Hinglish wording. The 14 harder eval requests. Reviews of the work, and tests of the live site |
| Claude Sonnet 5.6 and Haiku 5.5 | The model inside Genie, and in the evals |

Krishna approved the plan, the design, the rules and the wording. We know of no other AI tools.

**How the work was checked:**

- Tests for every rule, run on each push. In the last review rounds, each bug first got a test that
  failed.
- Reviews by the guide session, which had not written the code but had written much of the plan.
- Evals that score from the database and the tool calls. Only for requests that can't be met do they
  also check Genie's words. Their safety check shares no code with the app's rules.
- Reading the saved chats, because a passing score can hide a bad answer.

**Four real mistakes, and how they were caught:**

1. **A late yes ordered the wrong thing.** After "shall I get paneer tikka instead?", the reply "yes,
   place it" ordered the old ticket. A review found it. Genie now shows the ticket again and asks
   (`7313c7c`).
2. **A fix removed an allergy warning.** We stopped warning about egg when someone orders "egg fried
   rice". That also silenced "egg fried rice gives me hives". A review found it an hour later. Now only
   a plain order goes without the warning (`6ea7c82`, fixed in `8dc7285`).
3. **Genie offered something impossible.** It asked to raise a ₹150 limit for a dessert, in a city where
   nobody sells desserts, after 11 searches. The eval had passed. We found it by reading the chat
   (`748dde9`, `ab1b0fd`).
4. **An ordinary reply cancelled an allergy.** Genie asked what शहद means, and "send it to my office"
   closed the question. The allergy was lost. A review found it, one day after the code was written. Now
   only the name of a food closes it (`52c546c`).

## Limits

- **Addresses aren't geocoded.** Delivery time is measured from the middle of the city.
- **Menus only list 7 allergens:** dairy, gluten, soy, peanut, tree nut, egg and shellfish. Anything
  else is matched by dish name only, and the ticket says "Not confirmed".
- **Vegan can't be promised,** because the menus have no such label.
- **Opening hours are shown but not enforced.** Only restaurants marked closed refuse orders.
- **Voice depends on the browser.** The button is hidden where there is no speech engine. Some browsers
  send the audio to their maker. Speaking and reading aloud were tested with a real microphone on one
  phone only, a Redmi 15 5G with Chrome, in English and Hindi.
- **Hindi script is read from a word list.** For an unknown word that may be an allergy, Genie asks for
  the English one.
- **Genie has a daily spending limit** for each user, each network and the whole site. The order button
  still works after it is reached.
- **Rate limits are kept in memory,** so they start again when the server restarts.
- **Accounts are basic:** no email check and no password reset.
- **No payment,** no delivery fee and no tax. Group orders aren't built.
