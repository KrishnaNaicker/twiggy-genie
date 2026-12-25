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

## Get a test token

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

Fill in two lines of the new `.env`, in the repo's top folder:

```
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54329/twiggy_dev
WEB_ORIGINS=http://localhost:3000
```

Genie also needs an `ANTHROPIC_API_KEY`, and each reply costs money. Without one, the chat page only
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

## Bonus and good-to-have features

- **Hinglish:** the whole chat and ticket follow the user's language. Hindi script works too, also for
  a yes, an allergy or a diet.
- **Voice:** speak an order and hear the answer. The words are shown first and wait for Send, so a
  misheard order can be fixed.
- **Your usual:** after two orders from one place, a new chat offers it again. It goes through today's
  checks and still waits for a yes.
- **Time of day:** a new chat suggests breakfast, lunch, a snack or dinner by Indian time.
- **Live tracking:** the order's progress shows up in the chat by itself.

## Limits

- **Addresses aren't geocoded.** Delivery time is measured from the middle of the city.
- **Menus only list 7 allergens:** dairy, gluten, soy, peanut, tree nut, egg and shellfish. Anything
  else is matched by dish name only, and the ticket says "Not confirmed".
- **Vegan can't be promised,** because the menus have no such label.
- **Opening hours are shown but not enforced.** Only restaurants marked closed refuse orders.
- **Voice depends on the browser.** The button is hidden where there is no speech engine. Some browsers
  send the audio to their maker. We tested it with a stand-in, not yet with a real microphone.
- **Hindi script is read from a word list.** For an unknown word that may be an allergy, Genie asks for
  the English one.
- **Genie has a daily spending limit** for each user, each network and the whole site. The order button
  still works after it is reached.
- **Rate limits are kept in memory,** so they start again when the server restarts.
- **Accounts are basic:** no email check and no password reset.
- **No payment,** no delivery fee and no tax. Group orders aren't built.
