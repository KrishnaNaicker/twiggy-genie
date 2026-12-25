# Genie's web API

What the website needs to talk to Genie. The event shapes come from
[events.py](../backend/app/agent/events.py), and a test keeps this page in step with them.

All routes need `Authorization: Bearer <token>`. Read streams with `fetch`: the browser's
`EventSource` can't send that header.

| Route | Body | Answer |
|---|---|---|
| `POST /api/auth/logout` | none | `204`. The token stops working. |
| `POST /api/genie/conversations` | none | `201 {id}` |
| `GET /api/genie/conversations/{id}` | none | `{id, messages, limits, cart, preview, placed, busy, language, usual}` |
| `POST /api/genie/conversations/{id}/messages` | `{text, retry}` | stream |
| `POST /api/genie/conversations/{id}/order` | `{confirmation_id, ticked: []}` | stream |
| `POST /api/genie/conversations/{id}/ticket` | none | stream. Checks the cart and sends a new `preview`. It never orders. |
| `POST /api/genie/conversations/{id}/usual` | none | stream. Adds the user's usual to an empty cart, or the rest of it if an attempt broke off, and sends its `preview`. It never orders, and uses no model. |
| `GET /api/orders/{id}/events` | none | stream of `order_status` |

`GET /api/orders` lists the user's 20 latest orders, newest first: `{order_id, restaurant_name, lines,
total, delivery_address, placed_at, status, minutes_remaining, cancellable}`, with `lines[]` as
`{name, quantity, line_total}`.

## Streams

Each event has a name and one line of JSON:

```
event: text
data: {"text":"Here's a crisp dosa."}
```

- A stream ends with exactly one `done` or `error`. If it stops without one, the connection dropped.
- Lines that start with `:` are keep-alives. Skip them.
- Ignore event names and fields you don't know, since more may be added.

| Event | Data |
|---|---|
| `language` | `{language}`: `en` or `hinglish`. The user switched, so word the page's own lines the same way. Comes first in a reply. |
| `text` | `{text}`. Add it to the end of the current reply. |
| `tool_call` | `{id, tool, label, arguments}`. `label` is ready to show. |
| `tool_result` | `{id, ok, summary, code}`. Same `id` as its call. `code` is null when `ok` is true. |
| `cart` | `{cart, limits}`. The cart or a limit changed, so any ticket on screen is void. |
| `preview` | `{confirmation_id, expires_at, cart, delivery_address, total, stamps, needs, mentioned_allergens}` |
| `order` | `{order_id, status, total, eta_minutes, delivery_address, placed_at}`. The cart is now empty. |
| `order_status` | `{order_id, status, timeline, eta_minutes, minutes_remaining, cancellable}` |
| `done` | `{reason}` |
| `error` | `{code, message, retryable}`. `message` is ready to show. |

`done.reason` is one of:

| Reason | Meaning |
|---|---|
| `answered` | Genie said something and waits for the next message. |
| `question` | Genie needs one answer before it can go on. |
| `awaiting_yes` | A ticket is waiting. "Yes" in chat or the order button goes on from here. |
| `ordered` | The order was placed. |
| `delivery_finished` | Tracking is over: the order was delivered or cancelled. |

### Shapes inside events

- `cart`: `{restaurant_id, restaurant_name, restaurant_rating, lines, subtotal, total, eta_minutes,
  deliverable, delivery_problem}`. `restaurant_rating` is null unless Genie searched in this reply,
  so keep the last one shown for the same restaurant.
- `cart.lines[]`: `{dish_id, name, quantity, unit_price, line_total, safe_for_you, blocked_reasons,
  veg_type, spice_level, allergens}`
- `limits`: `{diet, avoid, max_total, max_dish_price, max_eta_minutes}`. Null or empty means not set.
- `stamps[]`: `{id, label, confirmed, detail}`. Code writes these after the checks ran. Show
  `confirmed: false` as "Not confirmed", never as a tick.
- `needs[]`: `{id, text}`. One tick box each. `id` is `HIGH_VALUE`, `OVER_BUDGET` or
  `UNVERIFIED_ALLERGENS`.

- `mentioned_allergens[]`: `{dish_id, name, allergens}`. Dishes that contain an allergen the user
  named in this chat without ruling it out, such as lemon rice after "I react badly to peanuts".
  Asking for a dish by a name that says it, like "peanut chikki please", doesn't count. Show it on
  the ticket, for example "Contains peanut". It has no tick box: the order button or the first yes
  covers it. Usually empty.

### A saved chat

Everything the website needs to draw a chat again after a reload.

- `messages[]`: `{role, text, by_button, steps}`. All of Genie's work for one message is one reply.
  `by_button` marks the line a button press left in the chat. That line is always in English.
- `steps[]`: `{id, tool, label, ok, summary, code, at}`, the same words as `tool_call` and
  `tool_result`. Chats from before 23 Dec 2026 have none.
- A user message with no reply after it, or a reply with an empty `text`, was cut off.
- `cart` is the user's cart now, with lines like the `cart` event's.
- `preview` is null unless the ticket can still be ordered: it hasn't expired, and the cart and
  profile are the same.
- `placed`: `{order, ticket}`, this chat's latest order and the `preview` it came from, or null.
- `busy`: Genie is still replying. Ask again in a moment.
- `language`: `en` or `hinglish`, as in the `language` event.
- `usual`: `{restaurant_id, restaurant_name, lines, total}` with `lines[]` as `{dish_id, name,
  quantity}`, to offer in a new chat. It needs two orders from one place that weren't cancelled, and
  has just passed today's diet, allergen, closed and city checks at today's prices. Null once the
  chat has a message or the cart a dish.

## Trying again

When a reply was cut off or failed, send the same `text` with `retry: true`. What the unfinished try
already did to the cart is then not done again. Leave `retry` out for a new message, even one with the
same words: "add one more" really adds another.

## Language

The server decides from the user's own words whether a chat is in English or in Hinglish. Hindi
script counts as Hinglish, and gets answers in Latin letters. "haan", "ok", numbers and dish names
change nothing. Everything in `text`, `label`, `summary`, `stamps`, `needs`, `blocked_reasons`,
`delivery_problem` and `message` is then in that language already. The page words its own lines the
same way, see [words.ts](../web/src/lib/words.ts).

When a message in Hindi script refuses something that the code can't read, or names it as an allergy,
Genie asks for the English word (`done: question`), one word at a time, and a `cart` event voids the
ticket. The word stays on every new ticket as a stamp with `confirmed: false` until the user names
the food. A word that was only refused also goes away after a direct "it's a city". One from an
allergy doesn't.

Voice needs nothing from the API. The browser turns speech into the text of an ordinary message, so
a spoken yes goes through the same check as a typed one.

## Placing an order

The button sends the ticket's `confirmation_id` and the ids of the ticked boxes. It goes through the
same gate as a "yes" in chat, uses no model, and works after a daily limit is reached.

- **All boxes ticked:** `tool_call`, `tool_result`, `order`, `text`, `done: ordered`.
- **A box is missing:** Genie asks about it, and nothing is ordered (`done: awaiting_yes`).
- **The ticket expired, or the cart or profile changed:** a new `preview` arrives and Genie asks again. Nothing is
  ordered, so clear the boxes.
- **The user named an allergen after the ticket was shown, and a dish contains it:** the same happens,
  and the new `preview` lists it in `mentioned_allergens`.

## Errors

Problems found before a stream starts are ordinary JSON, `{code, message, details}`:

| Status | Code |
|---|---|
| 401 | `UNAUTHORIZED` |
| 404 | `CONVERSATION_NOT_FOUND`, `ORDER_NOT_FOUND` |
| 409 | `CHAT_BUSY`: Genie is still replying. It frees itself within 2 minutes after a crash. |
| 409 | `CHAT_FULL`: start a new chat. The cart comes along. |
| 422 | `MESSAGE_TOO_LONG`, `INVALID_REQUEST` |
| 503 | `GENIE_UNAVAILABLE`: no API key is set. |

Later ones arrive as an `error` event: `DAILY_LIMIT_REACHED`, `MODEL_UNAVAILABLE`, `GENIE_RESTING`,
`SHOP_UNAVAILABLE`, `TOOK_TOO_LONG` or `INTERNAL_ERROR`. The saved chat stays usable. A half-written
reply isn't saved, so remove it from the screen.

`GENIE_RESTING` means that the chat won't work until someone fixes it: the Anthropic account has no
credit, the key was refused, or three calls in a row failed. Orders need no model, so a ticket that
is showing can still be ordered with its button. The server's log says which of these it is, in a
line starting with `genie is resting`.

If the user leaves in the middle of a reply, Genie stops. An order already being placed is finished
and saved first.
