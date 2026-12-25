# Architecture

One Python server holds the shop, the MCP server and Genie. A Next.js website talks to it, and Postgres
stores everything.

```mermaid
flowchart LR
    user([User]) --> web["Website<br/>Next.js on Vercel"]
    other(["Other AI assistants<br/>Claude, Cursor, MCP Inspector"])

    subgraph server["One Python server on Render"]
        api["Commerce API<br/>/api"]
        genie["Genie<br/>the chat agent"]
        mcp["MCP server<br/>/mcp"]
        rules["Services and rules<br/>search, cart, orders, guardrails"]
    end

    claude["Claude API"]
    db[("Postgres<br/>Supabase")]

    web -- "profile, cart, orders" --> api
    web -- "chat, answered as a stream" --> genie
    genie -- "picks the next step" --> claude
    genie -- "MCP, with the user's own token" --> mcp
    other -- "MCP, with a user's token" --> mcp
    api --> rules
    mcp --> rules
    rules --> db
    genie -- "saved chats, daily spending" --> db
```

The important line is the one from Genie to the MCP server. Genie has no back door: it changes the cart
and places orders through the same tools as any other assistant.

| Folder | What is in it |
|---|---|
| [backend/app/domain](backend/app/domain) | The rules, as plain functions without a database |
| [backend/app/services](backend/app/services) | Search, cart, preview, orders. The API and MCP share them |
| [backend/app/mcp](backend/app/mcp) | The MCP tools. They add no rules of their own |
| [backend/app/agent](backend/app/agent) | Genie |
| [backend/app/api](backend/app/api) | The web API |
| [backend/evals](backend/evals) | The evals |
| [web](web) | The website |

## One order, from message to delivery

The user writes "something spicy under ₹300, no peanuts".

1. **The message arrives.** The website sends it with the user's token. Genie reserves the chat, so two
   replies can't run at once, and streams everything that follows.
2. **Code reads the limits first.** It finds "under 300" and "no peanuts" in the text and saves them for
   this chat, whether or not Claude notices them.
3. **Claude picks tools.** It gets the profile, the limits and the cart, and calls for example
   `search_restaurants`. It never sees `place_order`.
4. **Every call is checked twice.** Genie checks this chat's limits, then the MCP server checks the
   profile. An unsafe dish is refused with a reason that Claude can act on.
5. **`preview_order` makes the ticket.** The server checks the whole cart and saves a confirmation id
   with a fingerprint of the cart, the address and an end time 5 minutes away. Claude isn't given
   the id.
6. **Code asks the question.** The total, the time, the address, "Not confirmed" and "Shall I place the
   order?" are written by code from the ticket, so they are always right.
7. **The user says yes,** in words or with the button. Code decides whether it was a clear yes, without
   Claude. "Yes, but make it two" isn't one.
8. **Code calls `place_order`** with the saved id. In one transaction the server locks the profile, the
   cart and the id, checks everything again, saves the order, marks the id as used and empties the cart.
9. **The order moves by itself.** Its status is worked out from the time it was placed: accepted after
   30 seconds, cooking after 90, then on the way and delivered. Cooking and driving run 15 times faster
   than real life. The website listens on a stream that sends each change.

## Data model

```mermaid
erDiagram
    users ||--o{ api_tokens : "logs in with"
    users ||--o| carts : has
    users ||--o{ cart_items : "has in the cart"
    users ||--o{ confirmations : previews
    users ||--o{ orders : places
    users ||--o{ conversations : chats
    restaurants ||--o{ dishes : serves
    restaurants ||--o{ carts : "is the cart's kitchen"
    restaurants ||--o{ orders : cooks
    dishes ||--o{ cart_items : "is in"
    confirmations ||--o| orders : becomes
```

| Table | What a row is |
|---|---|
| `users` | A person: login, diet, allergens, budget and delivery address |
| `api_tokens` | A login. Only a hash of the token, with an end date |
| `restaurants`, `dishes` | The dataset, loaded once. Users never change it |
| `carts` | A user's one cart, and the restaurant it is from |
| `cart_items` | One dish in a user's cart, 1 to 20 of it |
| `confirmations` | A preview: the total, what it covered, when it ends and whether it was used |
| `orders` | A placed order, with its own copy of the dishes, prices and address |
| `conversations` | A chat with Genie: its messages, its limits and the waiting ticket |
| `model_spend` | What Claude cost per day, for a user, an IP address or the whole site |

**How a cart or an order belongs to one user:**

- **Every private row carries a `user_id`.** For `carts` it is the primary key, so nobody can have two.
- **The user comes only from the token.** No route and no tool takes a user id.
- **Every lookup asks for the id and the user together.** Someone else's order or confirmation id gets
  the same answer as a made-up one, so nobody can find out that it exists.
- **One confirmation makes one order at most.** The database itself refuses a second order with the same
  `confirmation_id`.

An order keeps copies instead of pointing at the menu, so a later price change can't rewrite the past.

## Why the confirmation id lives in code

A prompt is a request. Code is a lock.

If "ask before ordering" were only an instruction, the wrong sentence in a menu or a confused model
could skip it. And other people's assistants connect here too, with prompts we never see.

So `place_order` can't work without an id that only `preview_order` hands out. The server refuses an id
that is made up, too old, already used, from another user, or from before the cart or address changed.
The checks are in [ordering.py](backend/app/services/ordering.py) and
[confirmations.py](backend/app/services/confirmations.py).

What it can't do: prove that another assistant really showed the preview to a person. For that we only
have the tool descriptions, which ask for it. In our own chat, code checks the yes as well.

## Guardrails in code

| Rule | How it works | Where |
|---|---|---|
| **Diet** | A table says which kinds of dish each diet allows. Jain also needs the menu's Jain label. | [guardrails.py](backend/app/domain/guardrails.py) |
| **Allergens** | A dish with one of the user's allergens is refused when it is added, previewed and ordered. "Milk", "kaju" and "prawns" are read as the menu's own words. | [guardrails.py](backend/app/domain/guardrails.py), [allergens.py](backend/app/domain/allergens.py) |
| **Allergens no menu lists** | Matched by dish name, and always reported as unverified. Genie asks the user to accept that. | [ordering.py](backend/app/services/ordering.py), [confirmation.py](backend/app/agent/confirmation.py) |
| **Above ₹2,000** | `place_order` refuses until the caller sends `HIGH_VALUE` back. In the chat that takes a second yes or a tick. The same goes for the user's own budget. | [guardrails.py](backend/app/domain/guardrails.py) |
| **Text hidden in menus** | When the data is loaded, a listing is cut at the first sentence that gives orders. No tool returns the original text. | [listing_text.py](backend/app/domain/listing_text.py) |
| **Address, price, user** | No tool takes them. They come from the profile, the menu and the token. An attempt to send one is refused. | [arguments.py](backend/app/mcp/arguments.py) |
| **Closed or in another city** | Refused when a dish is added, previewed and ordered. | [order_checks.py](backend/app/services/order_checks.py) |
| **Limits said in chat** | They can only make food rules stricter. Raising a price limit needs the user's own words. | [chat_limits.py](backend/app/domain/chat_limits.py), [limited_shop.py](backend/app/agent/limited_shop.py) |

Cutting the hidden text is only the first layer. If a new trick got past it, it still couldn't do much:
no tool can change the address, "closed" comes from a database column, and no text can make a
confirmation id.

## How Genie decides to ask or act

**Claude judges, and code sets the bounds.** The prompt says: act when there is anything to go on, such
as a dish, a cuisine, a taste, a price or a time. Ask only when there is nothing at all. "Something
nice" gets a question, "something spicy" gets a ticket.

Code makes sure that it doesn't get out of hand:

- **One question in a row.** Asking is a tool. If Genie has just asked, the tool refuses and tells it to
  act on its best guess.
- **12 tool calls per reply.** Near the end it is told to finish.
- **Going over a price or time limit** is refused, until the user agrees to a higher one.
- **A Hindi word that may be an allergy** and that the code can't read leads to a question too, without
  Claude.
- **Before an order** code always asks, and at most twice.

## Choices and trade-offs

- **One server for everything.** Simple and free to host. If it goes down, the shop and Genie go down
  together.
- **Genie uses MCP to talk to its own server.** Each call takes a little longer, but Genie can't get
  around a rule, and the tools are used all the time.
- **Claude never places an order.** Code does it after a clear yes. That makes it safe, but an unusual
  yes may be asked about again.
- **Word lists read allergies, diets and yes.** They cost nothing, work the same every time and can be
  tested. They don't know every wording, so Claude reads the message as well, and unknown words lead to
  "Not confirmed" more often than needed.
- **The order's status is worked out, not stored.** There is no background job to fail, and a restart
  changes nothing. It only fits a simulator.
- **MCP without sessions.** A restart cuts nobody off. In return, the server can't send messages to a
  client by itself.
- **Bearer tokens, no OAuth.** Easy to test with. Clients that only support an OAuth sign-in can't
  connect. Only a hash of each token is stored.
- **Limits on spending are in the database,** and set aside before each call to Claude, so many calls at
  once can't slip past them.
- **Sonnet by default.** The same evals run on Haiku, to compare price and quality.
