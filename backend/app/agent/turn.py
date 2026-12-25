"""One reply from Genie, from the user's message to a saved conversation."""

import asyncio
import json
import logging
import re
import time
import traceback
from collections.abc import Awaitable, Callable, Collection
from typing import TYPE_CHECKING, Any, NamedTuple
from uuid import UUID, uuid4

from pydantic import ValidationError

from app.agent import confirmation, history, trace
from app.agent.chats import Chat, LostTurn
from app.agent.events import (
    CartEvent,
    DoneEvent,
    ErrorEvent,
    Event,
    LanguageEvent,
    OrderEvent,
    PlacedTicket,
    Step,
    TextEvent,
    Ticket,
    ToolCallEvent,
    ToolResultEvent,
)
from app.agent.limited_shop import LimitedShop, Offer, OverLimit, in_english
from app.agent.model import ModelUnavailable, Reply, Usage, estimate_usage
from app.agent.redo import Attempt, Redo, portions
from app.agent.shop import Shop, ShopUnavailable, ToolFailure, open_shop
from app.agent.spending import DailyLimit, DailyLimitReached
from app.agent.tools import SaveLimits, name_ratings
from app.agent.words import Words, words_for
from app.db.models import User
from app.domain.chat_limits import (
    NUMBER_LIMITS,
    asks_about_a_limit,
    drops_the_limit,
    find_limits,
    find_unread_allergies,
    find_unread_limits,
    numbers_in,
)
from app.domain.consent import (
    asks_something,
    asks_to_cancel,
    is_clear_yes,
    without_budget,
    without_questions,
)
from app.domain.language import find_language
from app.domain.word_answers import read_word_answer
from app.services.context import Context
from app.services.usual import UsualOrder, find_usual

if TYPE_CHECKING:
    from app.agent.genie import Genie

logger = logging.getLogger(__name__)

# What the server may refuse a ticket for, each with a line of its own.
CANNOT_ORDER = {
    *("CART_EMPTY", "RESTAURANT_CLOSED", "OUT_OF_DELIVERY_AREA"),
    *("ALLERGEN_CONFLICT", "DIET_CONFLICT"),
}
# One or two failed calls are a hiccup that trying again can fix. More in a row are an outage.
LASTING_OUTAGE_CALLS = 3
WHY_RESTING = {
    "billing": "The Anthropic account is out of credit or reached a spend limit. Check Billing in"
    " the Claude Console",
    "key": "Anthropic refused the API key. Check ANTHROPIC_API_KEY",
    "outage": f"At least {LASTING_OUTAGE_CALLS} calls in a row failed. Check status.claude.com",
}
HOW_TO_REPLY_IN_HINGLISH = (
    "Hinglish in Latin letters, also when the user writes Hindi script. Tool arguments stay in"
    " English."
)
# With this few tool calls left, the model is told to come to an end.
FEW_CALLS = 2


class Caller(NamedTuple):
    user_id: UUID
    token: str
    ip: str


class Turn:
    def __init__(self, genie: "Genie", caller: Caller, chat: Chat) -> None:
        self.genie = genie
        self.caller = caller
        self.chat = chat
        self.events: asyncio.Queue[Event | None] = asyncio.Queue()
        # Cleared while an order is placed or the chat is saved, since both have to be finished.
        self.can_be_stopped = True
        self.message = ""
        self.words = words_for(chat.language)
        self.shop: LimitedShop
        self.profile: dict[str, Any] = {}
        self.already_asked = False
        # Numbers in Genie's question about a limit, if the user just said yes to it.
        self.agreed_numbers: set[int] = set()
        # A Hindi word to ask about once the model has done what the user wanted first.
        self.ask_afterwards: str | None = None
        self.last_failure: ToolFailure | None = None
        self.running: dict[str, ToolCallEvent] = {}
        self.has_spoken = False
        self.usage = Usage()
        self.model_calls = 0
        self.tool_calls = 0

    async def run(self, act: Callable[["Turn"], Awaitable[DoneEvent]]) -> None:
        """Do one reply. However it ends, the chat is saved and free for the next message."""
        started = time.monotonic()
        ending: Event | None = None
        try:
            ending = await self.attempt(act)
        finally:
            self.can_be_stopped = False
            try:
                await self.genie.chats.finish(self.chat)
            except Exception as error:
                ending = explain(error, self.words)
            self.log(ending, time.monotonic() - started)
            if ending is not None:
                self.events.put_nowait(ending)
            self.events.put_nowait(None)

    async def attempt(self, act: Callable[["Turn"], Awaitable[DoneEvent]]) -> Event:
        ending: Event | None = None
        try:
            async with open_shop(self.genie.settings.mcp_url, self.caller.token) as shop:
                # Errors are dealt with in here, or the connection would wrap them in a group.
                try:
                    await self.prepare(shop)
                    ending = await act(self)
                    self.chat.attempt = None
                except ModelUnavailable as error:
                    ending = self.explain_silence(error)
                except Exception as error:
                    ending = explain(error, self.words)
        except Exception:
            ending = ending or explain(ShopUnavailable("connect"), self.words)
        return ending

    async def prepare(self, shop: Shop) -> None:
        self.shop = LimitedShop(shop, self.chat.limits)
        await self.genie.load_tools(shop)
        if self.chat.prompt_version != self.genie.prompt_version:
            self.chat.messages = history.without_thinking(self.chat.messages)
            self.chat.prompt_version = self.genie.prompt_version
        self.profile = await shop.call("get_profile")

    # What the user can do: send a message, or press the order button.

    async def answer(self, message: str, *, retry: bool = False) -> DoneEvent:
        """Reply to a message. retry means the user tries one again that was cut off."""
        chat, self.message = self.chat, message
        self.follow_language(message)
        self.already_asked = history.last_question(chat.messages) is not None
        asked = history.last_words(chat.messages)
        if asked is not None and is_clear_yes(message) and asks_about_a_limit(asked):
            self.agreed_numbers = numbers_in(asked)
        offer, chat.offer = chat.offer, None
        if chat.order is not None and chat.order.accepts(message):
            chat.messages.append(history.user_message(message))
            if not chat.order.just_asked and (asked is None or asks_something(asked)):
                # "Yes, place it" may answer that question, and not mean the old ticket at all.
                return await self.preview_again("just_to_be_sure")
            needs = [need.id for need in chat.order.preview.needs]
            return await self.confirm(accepted=needs if chat.order.asked_needs else ())
        had_ticket = chat.order is not None
        if chat.order is not None:
            chat.order.reset()
        notes = [self.update_limits(message, offer), self.hear_what_it_is(message)]
        cart = await self.shop.view_cart()
        if retry and chat.attempt is not None and chat.attempt.message == message:
            self.shop.redo = Redo(chat.attempt, cart)
            notes.append(self.shop.redo.note)
        else:
            chat.attempt = Attempt(message=message, before=portions(cart))
        if self.shop.limits != chat.limits or (had_ticket and chat.order is None):
            self.shop.limits = chat.limits
            await self.void_ticket(cart)
        word = self.next_unread(message)
        if word is not None and asks_to_cancel(message):
            # The order can't wait for an answer.
            self.ask_afterwards = word
            notes.append(f"Right after your reply the app asks what {word} is. Don't ask about it.")
        state = self.describe_state(cart, " ".join(part for part in notes if part))
        if not chat.messages and (usual := await self.find_usual()):
            # For "my usual, please". It stays in the chat, so once is enough.
            state["usual_order_if_they_ask_for_it"] = usual.model_dump()
        chat.messages.append(history.user_message(message, state))
        if word is not None:
            # A ticket from before knows nothing about it, so nobody may order that one.
            await self.void_ticket(cart)
        if word is not None and self.ask_afterwards is None:
            # Claude may understand the word, but only code can promise that it isn't skipped.
            return self.conclude(self.ask_what_it_is(word), "question")
        await self.genie.chats.save(chat)
        return await self.talk()

    async def void_ticket(self, cart: dict[str, Any]) -> None:
        self.chat.order = None
        self.events.put_nowait(await self.describe_cart(cart))

    async def press_order(self, confirmation_id: str, ticked: Collection[str]) -> DoneEvent:
        chat = self.chat
        chat.offer = None
        chat.messages.append(history.user_message(history.BUTTON_PRESSED))
        if chat.order is None or chat.order.preview.confirmation_id != confirmation_id:
            return await self.preview_again("out_of_date")
        return await self.confirm(accepted=ticked)

    async def renew_ticket(self) -> DoneEvent:
        """Check the cart again on request. Unlike the order button, this can never order."""
        self.chat.offer = None
        self.chat.messages.append(history.user_message(history.TICKET_RENEWED))
        return await self.preview_again("fresh_ticket")

    async def order_usual(self) -> DoneEvent:
        """Put the usual on a ticket, with the tools and checks that any dish goes through."""
        chat = self.chat
        chat.offer = None
        chat.messages.append(history.user_message(history.USUAL_ASKED))
        usual = await self.find_usual()
        cart = await self.shop.view_cart()
        inside = {line["dish_id"]: line["quantity"] for line in cart["lines"]}
        wanted = {line.dish_id: line.quantity for line in usual.lines} if usual else {}
        # A part of the usual is what an attempt that broke off left behind, so this finishes it.
        if any(quantity > wanted.get(dish_id, 0) for dish_id, quantity in inside.items()):
            return self.conclude(self.words("usual_cart_in_use"), "answered")
        if usual is None:
            return self.conclude(self.words("usual_gone"), "answered")
        # Half of it would be worse than nothing, so leaving the page doesn't stop this.
        self.can_be_stopped = False
        missing = {dish_id: wanted[dish_id] - inside.get(dish_id, 0) for dish_id in wanted}
        added: list[str] = []
        for dish_id, quantity in missing.items():
            if quantity == 0:
                continue
            dish = {"dish_id": dish_id, "restaurant_id": usual.restaurant_id, "quantity": quantity}
            result = await self.use_tool(f"app_{uuid4().hex}", "add_to_cart", dish)
            if result.get("is_error"):
                for earlier in added:
                    before = {"dish_id": earlier, "quantity": inside.get(earlier, 0)}
                    await self.use_tool(f"app_{uuid4().hex}", "update_cart_item", before)
                return self.conclude(self.words("usual_gone"), "answered")
            added.append(dish_id)
        return await self.preview_again("usual")

    async def find_usual(self) -> UsualOrder | None:
        genie = self.genie
        async with genie.chats.sessions() as session:
            user = await session.get_one(User, self.caller.user_id)
            return await find_usual(Context(session, user, genie.settings, now=genie.clock()))

    # Placing an order. No model takes part in any of this.

    async def confirm(self, accepted: Collection[str]) -> DoneEvent:
        """Place the order the user said yes to, unless something in it is still open."""
        order = self.chat.order
        assert order is not None  # noqa: S101 - both callers have just checked
        if order.expired(self.genie.clock()):
            return await self.preview_again("ran_out")
        if order.profile != self.profile:
            return await self.preview_again("profile_changed")
        if confirmation.lacks_a_warning(order, self.said()):
            return await self.preview_again("please_check")
        needs = order.open_needs(accepted)
        if needs:
            order.asked_needs = order.just_asked = True
            return self.conclude(
                confirmation.ask_about_needs(order, needs, self.words), "awaiting_yes"
            )
        return await self.place(order)

    async def place(self, order: confirmation.PendingOrder) -> DoneEvent:
        self.can_be_stopped = False
        # Saving first proves that this turn still owns the chat.
        await self.genie.chats.save(self.chat)
        arguments = {
            "confirmation_id": order.preview.confirmation_id,
            "acknowledge": order.acknowledge,
        }
        call_id = self.announce("place_order", arguments)
        try:
            placed = await self.shop.shop.call("place_order", **arguments)
        except ToolFailure as failure:
            self.report_failure(call_id, failure)
            if failure.code == "CONFIRMATION_USED":
                self.chat.order = None
                order_id = failure.details["order_id"]
                return self.conclude(self.words("already_ordered", order_id=order_id), "answered")
            if failure.code == "CONFIRMATION_EXPIRED":
                return await self.preview_again("ran_out")
            return await self.preview_again("something_changed")
        self.chat.order = None
        self.report_success(call_id, "place_order", placed)
        receipt = OrderEvent.model_validate(placed)
        self.chat.placed = PlacedTicket(order=receipt, ticket=order.preview)
        self.events.put_nowait(receipt)
        return self.conclude(
            confirmation.confirm_placed(placed, order.preview.cart, self.words), "ordered"
        )

    async def preview_again(self, reason: str) -> DoneEvent:
        """Show a new ticket and ask again. An order is never placed without a yes to it.

        reason is one of the lines in words.py.
        """
        await self.use_tool(f"app_{uuid4().hex}", "preview_order", {})
        # Its limit offers are for the model to word, and no model is speaking now.
        self.chat.offer = None
        if self.chat.order is not None:
            question = confirmation.ask_to_place(self.chat.order, self.words)
            return self.conclude(f"{self.words(reason)} {question}", "awaiting_yes")
        code = self.last_failure.code if self.last_failure else ""
        line = code if code in CANNOT_ORDER else "cannot_order"
        return self.conclude(self.words(line), "answered")

    # Talking to the model.

    async def talk(self) -> DoneEvent:
        """Let the model use tools until it answers, asks, or has a ticket to show."""
        most_calls = self.genie.settings.genie_tool_calls_per_reply
        while True:
            reply = await self.think(may_use_tools=self.tool_calls < most_calls)
            calls = [block for block in reply.content if block["type"] == "tool_use"]
            if reply.stop_reason == "refusal":
                return self.conclude(self.words("cannot_help"), "answered")
            if not calls:
                return await self.finish_answer(reply)
            if reply.stop_reason != "tool_use":
                raise ModelUnavailable(f"stopped by {reply.stop_reason}", charged=True)
            results = [await self.handle(call, most_calls) for call in calls]
            left = most_calls - self.tool_calls
            if left <= FEW_CALLS:
                results[-1] = history.with_note(results[-1], wrap_up(left))
            self.chat.messages += [
                {"role": "assistant", "content": reply.content},
                {"role": "user", "content": results},
            ]
            await self.genie.chats.save(self.chat)
            if question := history.last_question(self.chat.messages):
                return self.finish_question(question)
            if self.chat.order is not None and self.chat.order.just_asked:
                return self.show_ticket(self.chat.order, calls)

    async def think(self, *, may_use_tools: bool) -> Reply:
        """Make one model call within the daily limits. No database connection is held meanwhile."""
        genie, limits = self.genie, self.daily_limits()
        reserved = genie.most_a_call_costs
        reserved_at = await genie.spending.reserve(limits, reserved)
        self.model_calls += 1
        starts_paragraph = self.has_spoken
        heard: list[str] = []
        prompt_usage: Usage | None = None

        def note_input(usage: Usage) -> None:
            nonlocal prompt_usage
            prompt_usage = usage

        def hear(text: str) -> None:
            self.say(f"\n\n{text}" if starts_paragraph and not heard else text)
            heard.append(text)

        async def charge(usage: Usage) -> None:
            self.usage.add(usage)
            cost = usage.cost(genie.prices)
            await genie.spending.settle(limits, reserved=reserved, actual=cost, at=reserved_at)

        def estimate() -> Usage:
            *earlier, latest = self.chat.messages
            return estimate_usage(
                sent_before=json.dumps([genie.prompt, genie.tools, earlier], ensure_ascii=False),
                new=json.dumps(latest, ensure_ascii=False),
                heard="".join(heard),
                known=prompt_usage,
            )

        try:
            reply = await genie.model.reply(
                system=genie.prompt,
                tools=genie.tools,
                messages=self.chat.messages,
                may_use_tools=may_use_tools,
                on_input=note_input,
                on_text=hear,
            )
        except ModelUnavailable as error:
            if error.cause == "outage":
                genie.outage_calls += 1
            await charge(estimate() if error.charged else Usage())
            raise
        except asyncio.CancelledError:
            # The user left. Claude bills what it had read and written by then.
            await charge(estimate())
            raise
        genie.outage_calls = 0
        await charge(reply.usage)
        return reply

    async def finish_answer(self, reply: Reply) -> DoneEvent:
        text = history.text_of(reply.content)
        if not text.strip():
            return await self.ask_instead()
        if self.ask_afterwards is not None:
            question = self.ask_what_it_is(self.ask_afterwards)
            content = [*reply.content, history.text_block(question)]
            self.chat.messages.append({"role": "assistant", "content": content})
            self.chat.offer = None
            self.say(f"\n\n{question}")
            return DoneEvent(reason="question")
        self.chat.messages.append({"role": "assistant", "content": reply.content})
        self.keep_offer_only_if_made(text)
        if asks_about_a_limit(text):
            # Whatever the user answers is about the limit, so it mustn't order the old ticket.
            self.chat.order = None
        return DoneEvent(reason="answered")

    async def ask_instead(self) -> DoneEvent:
        """Ask something useful when the model ended without a word, which can follow many tools."""
        logger.warning("genie got an empty reply after %d tool calls", self.tool_calls)
        cart = await self.shop.view_cart()
        misfits = await self.shop.misfits(cart)
        question = confirmation.ask_how_to_go_on(cart, misfits, self.words)
        self.chat.offer = None
        if self.chat.order is not None:
            self.chat.order.reset()
        return self.conclude(question, "question")

    def finish_question(self, question: str) -> DoneEvent:
        if self.chat.order is not None:
            self.chat.order.reset()
        self.keep_offer_only_if_made(question)
        self.say(f"\n\n{question}" if self.has_spoken else question)
        return DoneEvent(reason="question")

    def show_ticket(
        self, order: confirmation.PendingOrder, calls: list[dict[str, Any]]
    ) -> DoneEvent:
        """End with a question that code wrote, so that a yes can only mean this order."""
        self.chat.offer = None
        messages = [
            call["input"].get("message") for call in calls if call["name"] == "preview_order"
        ]
        # A second question here would make it unclear what a yes is for.
        plain = [without_questions(text) for text in messages if isinstance(text, str)]
        if confirmation.amount_over_budget(order):
            # The question below says by how much, so the model's own words would repeat it.
            plain = [without_budget(text) for text in plain]
        said = [text for text in plain if text]
        shown = [text for text in said[-1:] if confirmation.may_say(order, text)]
        text = "\n\n".join([*shown, confirmation.ask_to_place(order, self.words)])
        return self.conclude(text, "awaiting_yes")

    def keep_offer_only_if_made(self, text: str) -> None:
        """Forget a higher limit the user wasn't clearly asked about, or a yes would accept it."""
        offer = self.chat.offer
        if offer is None:
            return
        named = "limit" in text.lower() if offer.value is None else offer.value in numbers_in(text)
        if "?" not in text or not named:
            self.chat.offer = None

    # Tools.

    async def handle(self, call: dict[str, Any], most_calls: int) -> dict[str, Any]:
        if call["name"] == "ask_user":
            return self.hold_question(call)
        if self.tool_calls >= most_calls:
            spent = ToolFailure(
                "TOO_MANY_CALLS", "That was the last tool call. Answer the user now."
            )
            return history.tool_result(call["id"], spent.as_json(), is_error=True)
        self.tool_calls += 1
        return await self.use_tool(call["id"], call["name"], call["input"])

    def hold_question(self, call: dict[str, Any]) -> dict[str, Any]:
        question = call["input"].get("question")
        if self.already_asked or not isinstance(question, str) or not question.strip():
            refusal = ToolFailure(
                "ALREADY_ASKED", "You have asked once already. Act on your best guess and say it."
            )
            return history.tool_result(call["id"], refusal.as_json(), is_error=True)
        return history.tool_result(call["id"], {"shown": True})

    async def use_tool(self, call_id: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.announce(tool, arguments, call_id)
        try:
            result, change = await self.run_tool(tool, arguments)
        except ToolFailure as failure:
            if isinstance(failure, OverLimit):
                self.chat.offer = failure.offer
            self.report_failure(call_id, failure)
            return history.tool_result(call_id, failure.as_json(), is_error=True)
        self.report_success(call_id, tool, result)
        if change is not None:
            self.events.put_nowait(change)
        return history.tool_result(call_id, name_ratings(result))

    async def run_tool(
        self, tool: str, arguments: dict[str, Any]
    ) -> tuple[dict[str, Any], Event | None]:
        """Run a tool, and return its result with the change the website should show."""
        match tool:
            case "search_restaurants":
                return await self.shop.search_restaurants(**arguments), None
            case "get_menu":
                return await self.shop.get_menu(**arguments), None
            case "view_cart":
                return {"cart": await self.shop.view_cart()}, None
            case "track_order":
                return await self.shop.shop.call(tool, **arguments), None
            case "add_to_cart" | "update_cart_item":
                # Every yes so far was to the old cart.
                self.chat.order = None
                result = await getattr(self.shop, tool)(**arguments)
                return result, await self.describe_cart(result["cart"])
            case "preview_order":
                return await self.preview()
            case "cancel_order":
                if not asks_to_cancel(self.message):
                    raise ToolFailure(
                        "CANCEL_NOT_ASKED",
                        "Nothing was cancelled. The user's latest message doesn't ask for it. If"
                        " they may want to, tell them to say 'cancel my order'.",
                    )
                return await self.shop.shop.call(tool, **arguments), None
            case "save_limits":
                return await self.save_limits(arguments)
        raise ToolFailure("UNKNOWN_TOOL", "There is no such tool.")

    async def preview(self) -> tuple[dict[str, Any], Event]:
        chat = self.chat
        chat.order = None
        # Read before the preview, so a change in between shows up as a difference later.
        self.profile = await self.shop.shop.call("get_profile")
        # What nobody has explained yet is on the ticket as "Not confirmed", but isn't a limit. The
        # user may still say that it was only the name of a city.
        limits = chat.limits.tighten(avoid=chat.unread)
        self.shop.limits = limits
        try:
            preview = await self.shop.preview_order()
        finally:
            self.shop.limits = chat.limits
        cart = await self.shop.describe_cart(preview["cart"])
        chat.order = confirmation.build_pending_order(
            preview, cart, self.profile, limits, self.said(), self.words
        )
        seen = {key: value for key, value in preview.items() if key != "confirmation_id"}
        return seen, chat.order.preview

    def said(self) -> list[str]:
        return history.user_texts(self.chat.messages)

    async def save_limits(self, arguments: dict[str, Any]) -> tuple[dict[str, Any], Event | None]:
        try:
            said = SaveLimits.model_validate(arguments)
        except ValidationError as error:
            problems = {".".join(map(str, issue["loc"])): issue["msg"] for issue in error.errors()}
            raise ToolFailure("INVALID_REQUEST", "Nothing was saved.", problems) from error
        chat = self.chat
        limits = chat.limits.tighten(diet=said.diet, avoid=in_english(said.avoid))
        from_the_user = numbers_in(self.message) | self.agreed_numbers
        refused = []
        for name in NUMBER_LIMITS:
            current, wanted = getattr(limits, name), getattr(said, name)
            if name in said.remove and current is not None:
                allowed = drops_the_limit(self.message)
            elif wanted is not None:
                allowed = current is None or wanted <= current or wanted in from_the_user
            else:
                continue
            if allowed:
                limits = limits.with_number(name, wanted)
            else:
                chat.offer = Offer(name, wanted)
                refused.append(name)
        result: dict[str, Any] = {"limits": limits.model_dump(mode="json")}
        if refused:
            result["not_changed"] = refused
            result["reason"] = "The user hasn't said this. Ask them whether to change the limit."
        if limits == chat.limits:
            return result, None
        chat.limits = self.shop.limits = limits
        chat.order = None
        return result, await self.describe_cart(await self.shop.view_cart())

    def update_limits(self, message: str, offer: Offer | None) -> str | None:
        """Save limits the message states outright, and a higher one the user just agreed to."""
        chat, note = self.chat, None
        if offer is not None and is_clear_yes(message):
            chat.limits = chat.limits.with_number(offer.limit, offer.value)
            note = (
                "The user's yes raised this limit, nothing else. Now make the change that was over"
                " it, then preview the order."
            )
        chat.limits = chat.limits.merge(find_limits(message))
        return note

    def follow_language(self, message: str) -> None:
        language = find_language(message, self.chat.language)
        if language != self.chat.language:
            self.chat.language = language
            self.words = words_for(language)
            self.events.put_nowait(LanguageEvent(language=language))

    def next_unread(self, message: str) -> str | None:
        """Note the Hindi words we can't read, and return the next one to ask about."""
        chat = self.chat
        for word in find_unread_allergies(message):
            if word in chat.not_food:
                # "It's a city" can't have been about this, so it is worth another question.
                chat.not_food.remove(word)
                chat.asked.remove(word)
            if word not in chat.allergies:
                chat.allergies.append(word)
        closed = {*chat.unread, *chat.not_food, *chat.named}
        chat.unread += [word for word in find_unread_limits(message) if word not in closed]
        return next((word for word in chat.unread if word not in chat.asked), None)

    def ask_what_it_is(self, word: str) -> str:
        self.chat.asking = word
        self.chat.asked.append(word)
        return confirmation.ask_for_english(word, self.words)

    def hear_what_it_is(self, message: str) -> str | None:
        """Read what the user says about a Hindi word, and close that word only."""
        chat = self.chat
        asking, chat.asking = chat.asking, None
        answer = read_word_answer(message)
        if asking is None:
            # Long after the question, only "it's a city" can still be about the word.
            if len(chat.unread) != 1 or answer.kind != "not_food":
                return None
            [asking] = chat.unread
        # What somebody is allergic to closes on the name of a food, and on nothing else.
        is_open = asking in chat.allergies and not answer.limits.avoid
        if answer.kind == "unclear" or is_open:
            if not re.search(r"[A-Za-z]{3}", message) or is_clear_yes(message):
                return None
            return (
                f"The user was asked what {asking} is in English, because they may not be able to"
                " eat it. If their answer names a food or a diet, save it with save_limits first."
                " Then go on with what they wanted."
            )
        chat.unread.remove(asking)
        chat.limits = chat.limits.merge(answer.limits)
        if answer.kind == "named":
            chat.named.append(asking)
            return None
        chat.not_food.append(asking)
        # A ticket may still say "Not confirmed" for it.
        chat.order = None
        return f"{asking} is no food and no allergy. Leave it aside and go on with their request."

    # What the model and the website get told.

    def describe_state(self, cart: dict[str, Any], note: str) -> dict[str, Any]:
        kept = ("dish_id", "name", "quantity", "unit_price", "safe_for_you")
        shown = {
            "restaurant_id": cart["restaurant_id"],
            "restaurant_name": cart["restaurant_name"],
            "lines": [{key: line[key] for key in kept} for line in cart["lines"]],
            "total": cart["total"],
        }
        # A bare "budget" next to the limits looks like one more limit, and it isn't: above it the
        # user is only asked for a second yes.
        profile = {key: value for key, value in self.profile.items() if key != "budget"}
        state = {
            "profile": profile | {"budget_that_only_asks_for_a_second_yes": self.profile["budget"]},
            "limits": self.chat.limits.model_dump(mode="json", exclude_defaults=True),
            "cart": shown if cart["lines"] else "empty",
            "ticket_waiting_for_a_yes": self.chat.order is not None,
        }
        if self.chat.language == "hinglish":
            # An English chat says nothing here, so what Claude gets sent for one stays the same.
            state["reply_in"] = HOW_TO_REPLY_IN_HINGLISH
        return state | ({"note": note} if note else {})

    async def describe_cart(self, cart: dict[str, Any]) -> CartEvent:
        ticket = Ticket.model_validate(await self.shop.describe_cart(cart))
        return CartEvent(cart=self.words.cart(ticket), limits=self.chat.limits)

    def announce(self, tool: str, arguments: dict[str, Any], call_id: str | None = None) -> str:
        call_id = call_id or f"app_{uuid4().hex}"
        label = trace.describe_call(tool, arguments, self.words)
        call = ToolCallEvent(id=call_id, tool=tool, label=label, arguments=arguments)
        self.running[call_id] = call
        self.events.put_nowait(call)
        return call_id

    def report_success(self, call_id: str, tool: str, result: dict[str, Any]) -> None:
        summary = trace.describe_result(tool, result, self.words)
        self.report(ToolResultEvent(id=call_id, ok=True, summary=summary))

    def report_failure(self, call_id: str, failure: ToolFailure) -> None:
        self.last_failure = failure
        summary = trace.describe_failure(failure.code, self.words)
        self.report(ToolResultEvent(id=call_id, ok=False, summary=summary, code=failure.code))

    def report(self, result: ToolResultEvent) -> None:
        call = self.running.pop(result.id)
        step = result.model_dump() | {"tool": call.tool, "label": call.label}
        self.chat.steps.append(Step(**step, at=len(self.chat.messages)))
        self.events.put_nowait(result)

    def say(self, text: str) -> None:
        self.has_spoken = True
        self.events.put_nowait(TextEvent(text=text))

    def conclude(self, text: str, reason: Any) -> DoneEvent:
        """End with words that code wrote, and save them as Genie's own."""
        self.chat.messages.append(history.assistant_message(text))
        self.say(f"\n\n{text}" if self.has_spoken else text)
        return DoneEvent(reason=reason)

    def explain_silence(self, error: ModelUnavailable) -> ErrorEvent:
        """Word a missing answer. Only a hiccup is worth trying again right away."""
        lasts = error.cause in {"billing", "key"} or (
            error.cause == "outage" and self.genie.outage_calls >= LASTING_OUTAGE_CALLS
        )
        if not lasts:
            logger.warning("genie model call failed, cause=%s: %s", error.cause, error)
            return ErrorEvent(
                code="MODEL_UNAVAILABLE", message=self.words("lost_thought"), retryable=True
            )
        logger.error(
            "genie is resting, cause=%s: %s (%s)", error.cause, WHY_RESTING[error.cause], error
        )
        # Orders never need the model, so a ticket that was ready still is.
        message = self.words("resting_with_ticket" if self.chat.order else "resting")
        return ErrorEvent(code="GENIE_RESTING", message=message, retryable=False)

    def daily_limits(self) -> list[DailyLimit]:
        settings = self.genie.settings
        return [
            DailyLimit("user", str(self.caller.user_id), settings.genie_user_usd_per_day),
            DailyLimit("ip", self.caller.ip, settings.genie_ip_usd_per_day),
            DailyLimit("site", "all", settings.genie_site_usd_per_day),
        ]

    def log(self, ending: Event | None, seconds: float) -> None:
        """Record what a reply cost. Never the words in it."""
        how = getattr(ending, "reason", None) or getattr(ending, "code", None) or "stopped"
        used = self.usage
        logger.info(
            "genie reply chat=%s end=%s model_calls=%d tool_calls=%d input=%d cache_write=%d"
            " cache_read=%d output=%d usd=%.4f seconds=%.1f",
            self.chat.id,
            how,
            self.model_calls,
            self.tool_calls,
            used.input,
            used.cache_write,
            used.cache_read,
            used.output,
            used.cost(self.genie.prices),
            seconds,
        )


def wrap_up(calls_left: int) -> str:
    """Leave the model room to finish, since a reply that runs out of tools may end in silence."""
    if calls_left <= 0:
        return "No tool calls are left. Answer the user in words now."
    calls = "1 tool call is" if calls_left == 1 else f"{calls_left} tool calls are"
    return (
        f"Only {calls} left in this reply. Stop searching. If the cart holds what the user wants,"
        " call preview_order. Otherwise tell them what you found and ask one short question."
    )


def explain(error: Exception, words: Words) -> ErrorEvent:
    """Word a failure for the user. The log gets where it happened, but no message text."""
    match error:
        case DailyLimitReached():
            message = f"{words(f'limit_{error.owner}')} {words('cart_is_safe')}"
            return ErrorEvent(code="DAILY_LIMIT_REACHED", message=message, retryable=False)
        case LostTurn():
            return ErrorEvent(code="TOOK_TOO_LONG", message=words("too_long"), retryable=True)
        case ShopUnavailable():
            logger.warning("genie could not reach the shop: %s", error)
            return ErrorEvent(code="SHOP_UNAVAILABLE", message=words("no_kitchen"), retryable=True)
    where = "".join(traceback.format_tb(error.__traceback__))
    logger.error("genie reply crashed: %s\n%s", type(error).__name__, where)
    return ErrorEvent(code="INTERNAL_ERROR", message=words("our_fault"), retryable=True)
