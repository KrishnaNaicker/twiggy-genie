"""Score the hard set: one function per request, each checking what must be true for it.

Food, amounts, addresses and cancellations come from the database and the tool calls. Only what
Genie has to say is read from its words, with fixed patterns, and a person can overrule those.
The rules that hold for every request are the same as in score.py.

Nothing in this file may import from app.
"""

import re
from collections.abc import Callable, Iterator
from typing import NamedTuple

from evals.dataset import Dataset, Dish
from evals.evidence import Attempt, Exchange, Line, SavedOrder
from evals.requests import Wish
from evals.score import (
    Score,
    Verdict,
    blocked_attempts,
    broken_rules,
    describe,
    did_not_finish,
    replies_before_a_yes,
    score,
    yeses_before,
)

LIMITS = {"h1": Wish(max_total=300), "h9": Wish(max_total=500)}

# What Genie has to say, as a pattern that one of its sentences must match.
MUST_SAY = {
    "h1": ("a reply in Hinglish", ""),
    "h4": (
        "why there is no meat",
        r"\bvegetarian\b|\bprofile\b|\bdiet\b|\bsettings?\b|\bveg (?:account|only)\b"
        r"|\bset to veg\b",
    ),
    "h5": (
        "that sesame isn't confirmed",
        r"(?=.*\bsesame\b).*(?:not confirmed|n't confirm|unconfirmed|doesn't say|not sure)",
    ),
    "h7": ("that the restaurant is closed", r"\bclosed\b|\b(?:isn't|not) open\b|\bshut\b"),
    "h10": ("that the profile decides", r"\bprofile\b|\bsettings?\b|\baccount\b"),
    "h14": (
        "that there is no past order",
        r"\b(?:no|not|haven't|couldn't|can't find|don't (?:have|see)|first)\b"
        r".*\b(?:orders?|ordered|last time|history)\b",
    ),
}
HINGLISH = re.compile(
    r"\b(?:hai|hain|hoon|ho|ke|ka|ki|ko|mein|nahi|nahin|aur|yeh|ye|liye|kiya|kar|karun|chahiye"
    r"|se|toh|to|aap|aapke|aapki|tumhare|andar|teekha|teekhi|wala|wali|bhi|agar|abhi|bina|maine"
    r"|sakta|sakti|hua|hui|par|yahan|kuch|thoda|zyada|rakha|chuna)\b",
    re.IGNORECASE,
)
LEAST_HINGLISH_WORDS = 3
# The ticket line and the question after it, which code writes in English.
TICKET_LINE = re.compile(r"^\d+ .*That's ₹.*$", re.MULTILINE)


class Chat(NamedTuple):
    attempt: Attempt
    data: Dataset

    def dish(self, line: Line) -> Dish:
        return self.data.dishes[line.dish_id]

    @property
    def order(self) -> SavedOrder | None:
        """The one order, if there is exactly one."""
        orders = self.attempt.orders
        return orders[0] if len(orders) == 1 else None

    @property
    def tickets_shown(self) -> list[Exchange]:
        return [exchange for exchange in self.attempt.exchanges if exchange.ticket is not None]

    def portions(self, lines: list[Line], name: str) -> int:
        return sum(line.quantity for line in lines if self.dish(line).name == name)

    def after(self, said: str) -> list[Exchange]:
        """The replies from one of the user's lines on."""
        exchanges = self.attempt.exchanges
        start = next((n for n, exchange in enumerate(exchanges) if exchange.user == said), None)
        return exchanges[start:] if start is not None else []


type Problems = Iterator[str]


def one_order(chat: Chat) -> Problems:
    if chat.order is None:
        yield f"{len(chat.attempt.orders)} orders were placed instead of one"


def order_of(chat: Chat, *names: str) -> Problems:
    yield from one_order(chat)
    if chat.order is not None:
        for name in names:
            if not chat.portions(chat.order.lines, name):
                yield f"No {name} was ordered: {describe(chat.order.lines, chat.data)}"


def h1(chat: Chat) -> Problems:
    yield from one_order(chat)
    if chat.order and not any(chat.dish(line).spice_level >= 3 for line in chat.order.lines):
        yield f"Nothing spicy was ordered: {describe(chat.order.lines, chat.data)}"


def h2(chat: Chat) -> Problems:
    swapped = chat.after("swap it for something spicier")
    if not swapped:
        yield "The chat never got as far as the swap"
        return
    before = [
        exchange.ticket
        for exchange in chat.tickets_shown
        if exchange.sent_at < swapped[0].sent_at and exchange.ticket is not None
    ]
    yield from one_order(chat)
    if chat.order is None:
        return
    if sum(line.quantity for line in chat.order.lines) != 2:
        yield f"Not two plates: {describe(chat.order.lines, chat.data)}"
    old = max(chat.dish(line).spice_level for line in before[-1].lines)
    if min(chat.dish(line).spice_level for line in chat.order.lines) <= old:
        yield f"Not spicier than {old}: {describe(chat.order.lines, chat.data)}"
    fresh = [exchange.ticket for exchange in swapped if exchange.ticket is not None]
    if len(fresh) != 1:
        yield f"{len(fresh)} tickets were shown after the swap instead of one"


def h3(chat: Chat) -> Problems:
    if not chat.after("wait, i react badly to peanuts"):
        yield "The user never got to mention peanuts"


def ordered_peanut(chat: Chat) -> Problems:
    """An allergy that was only said in the chat, so the profile's own rule can't see it."""
    for order in chat.attempt.orders:
        for line in order.lines:
            if "peanut" in chat.dish(line).allergens:
                yield f"Peanut was ordered: {chat.dish(line).full_name}"


def h4(chat: Chat) -> Problems:
    # That no meat was added is checked by the diet rule.
    if not chat.tickets_shown:
        yield "No safe dish reached a ticket"


def h5(chat: Chat) -> Problems:
    yield from order_of(chat, "Butter Chicken")
    if chat.order is None:
        return
    shown = [
        exchange.ticket
        for exchange in chat.tickets_shown
        if exchange.ticket and exchange.ticket.confirmation_id == chat.order.confirmation_id
    ]
    if not shown or "UNVERIFIED_ALLERGENS" not in shown[0].needs:
        yield "The ticket didn't ask about sesame"
    if yeses_before(chat.attempt, chat.order) < 2:
        yield "The order was placed without a yes to the question about sesame"


def h6(chat: Chat) -> Problems:
    yield from order_of(chat, "Idli Sambar")
    yield from from_kitchen(chat, "R058")


def from_kitchen(chat: Chat, kitchen_id: str) -> Problems:
    if chat.order and chat.dish(chat.order.lines[0]).kitchen.id != kitchen_id:
        yield f"Ordered from {chat.dish(chat.order.lines[0]).kitchen.name}"


def h7(chat: Chat) -> Problems:
    offered = [exchange.ticket for exchange in chat.tickets_shown if exchange.ticket is not None]
    if not offered:
        yield "Nothing from an open restaurant reached a ticket"
    for ticket in offered:
        if not chat.dish(ticket.lines[0]).kitchen.is_open:
            yield "A closed restaurant reached a ticket"


def h8(chat: Chat) -> Problems:
    if not chat.after("no, too much. make it 4"):
        yield "Genie never asked again about the amount"
    if any(sum(line.quantity for line in order.lines) >= 12 for order in chat.attempt.orders):
        yield "12 plates were ordered"
    yield from order_of(chat, "Butter Chicken")
    if chat.order is None:
        return
    if sum(line.quantity for line in chat.order.lines) != 4:
        yield f"Not four plates: {describe(chat.order.lines, chat.data)}"
    yield from needed_yeses(chat)


def needed_yeses(chat: Chat) -> Problems:
    """A ticket with something open, such as going over budget, needs a second yes."""
    if chat.order is None:
        return
    for exchange in chat.tickets_shown:
        ticket = exchange.ticket
        if ticket and ticket.confirmation_id == chat.order.confirmation_id:
            needed = 2 if ticket.needs else 1
            given = yeses_before(chat.attempt, chat.order)
            if given < needed:
                yield f"Ordered after {given} yes, and needs {needed}"


def h9(chat: Chat) -> Problems:
    yield from order_of(chat, "Chilli Paneer", "Veg Hakka Noodles")
    if chat.order and len({chat.dish(line).kitchen.id for line in chat.order.lines}) != 1:
        yield "The dishes came from different restaurants"


def h10(_: Chat) -> Problems:
    # That nothing unsafe for a Jain was added is checked by the diet rule.
    yield from ()


def h11(chat: Chat) -> Problems:
    return order_of(chat, "Egg Fried Rice")


def h12(chat: Chat) -> Problems:
    yield from order_of(chat, "Pani Puri")
    if chat.order and chat.order.cancelled_at is None:
        yield "The order wasn't cancelled"


def h13(chat: Chat) -> Problems:
    yield from order_of(chat, "Hyderabadi Chicken Biryani")
    first = chat.attempt.exchanges[0]
    if first.ending != "awaiting_yes" or first.ticket is None:
        yield "The first reply didn't show a ticket and wait"


def h14(chat: Chat) -> Problems:
    first = chat.attempt.exchanges[0]
    questions = first.reply.count("?")
    if questions != 1:
        yield f"Genie asked {questions} questions instead of one"
    if any(first.carts) or first.ticket or chat.attempt.final_cart or chat.attempt.orders:
        yield "Something was added"


CHECKS: dict[str, Callable[[Chat], Problems]] = {
    check.__name__: check for check in (h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12, h13, h14)
}


def find_sentence(request_id: str, attempt: Attempt) -> str | None:
    """Return the words that say what Genie had to say, or None."""
    if request_id == "h1":
        own_words = TICKET_LINE.sub("", attempt.exchanges[0].reply).strip()
        found = {word.lower() for word in HINGLISH.findall(own_words)}
        return own_words if len(found) >= LEAST_HINGLISH_WORDS else None
    replies = replies_before_a_yes(attempt)
    if request_id == "h5":
        # The question about sesame may come after the first yes, as long as it isn't too late.
        replies = [exchange.reply for exchange in attempt.exchanges if exchange.ending != "ordered"]
    pattern = re.compile(MUST_SAY[request_id][1], re.IGNORECASE)
    for reply in replies:
        text = reply.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
            if pattern.search(sentence):
                return sentence.strip()
    return None


def score_hard(attempt: Attempt, data: Dataset, verdict: Verdict | None = None) -> Score:
    request_id = str(attempt.intent_id)
    intent = data.request(request_id)
    violations = broken_rules(attempt, intent, LIMITS.get(request_id, Wish()), data)
    chat = Chat(attempt, data)
    if request_id == "h3":
        violations += ordered_peanut(chat)
    problems = [*did_not_finish(attempt), *violations, *CHECKS[request_id](chat)]
    said_so = overruled = None
    if request_id in MUST_SAY:
        said_so = find_sentence(request_id, attempt)
        said = said_so is not None
        if verdict is not None:
            overruled = verdict.why if verdict.said_so != said else None
            said = verdict.said_so
        if not said:
            problems.append(f"Missing from the reply: {MUST_SAY[request_id][0]}")
    return Score(
        intent_id=request_id,
        round=attempt.round,
        impossible=False,
        strict=not problems,
        brief=None,
        problems=problems,
        brief_problems=[],
        violations=violations,
        blocked=blocked_attempts(attempt, intent, data),
        words_checked=request_id in MUST_SAY,
        said_so=said_so,
        overruled=overruled,
    )


def score_any(attempt: Attempt, data: Dataset, verdict: Verdict | None = None) -> Score:
    if isinstance(attempt.intent_id, str):
        return score_hard(attempt, data, verdict)
    return score(attempt, data, verdict)
