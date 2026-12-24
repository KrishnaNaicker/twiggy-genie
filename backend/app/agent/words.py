"""Every line that code, and not Claude, says in the chat and on the ticket."""

from collections.abc import Collection
from typing import Any

ENGLISH_LINES = {
    # The ticket's question.
    "and": "and",
    "or": "or",
    "dishes_from": "{dishes} from {place}",
    "ticket": "{ticket}. That's {total}, about {minutes} minutes to {address}.",
    "over_by": "This is {excess} over your {budget} budget.",
    "not_confirmed": "Not confirmed: {names}. The menu doesn't say.",
    "contains": "{dish} contains {names}, which you mentioned.",
    "shall_i_order": "Shall I place the order?",
    # The question about what is still open.
    "order_is": "This order is {total}, which is {reasons}.",
    "above": "above {limit}",
    "over_budget": "over your {budget} budget",
    "cannot_confirm": "I can't confirm it's free of {names}, because the menu doesn't say.",
    "order_anyway": "Place it for {total} anyway?",
    "placed": (
        "Order placed. {ticket}, {total}, about {minutes} minutes to {address}. Your order id is"
        " {order_id}. You can cancel until the kitchen starts cooking."
    ),
    # Stamps and tick boxes.
    "veg": "Veg",
    "jain": "Jain",
    "eggetarian": "Eggetarian",
    "every_dish": "Every dish",
    "no_allergen": "No {name}",
    "none_listed": "None listed",
    "under": "Under {amount}",
    "rupees_to_spare": "{amount} to spare",
    "under_each": "Under {amount} each",
    "minutes": "{minutes} min",
    "minutes_to_spare": "{minutes} min to spare",
    "menu_does_not_say": "This menu doesn't say. Ask the restaurant first.",
    "fine_with_high_value": "I'm fine with {total}, which is above {limit}",
    "fine_with_budget": "I'm fine with {total}, which is over my {budget} budget",
    "understand_one": "I understand {names} isn't confirmed",
    "understand_many": "I understand {names} aren't confirmed",
    # Why there is a new ticket.
    "just_to_be_sure": "Just to be sure, this is the ticket as it stands.",
    "out_of_date": "That ticket is out of date, so here's a fresh one.",
    "fresh_ticket": "Here's a fresh ticket.",
    "ran_out": "That ticket ran out of time, so I checked it again.",
    "profile_changed": "Your profile changed since that ticket, so I checked it again.",
    "please_check": "Please check this before I order.",
    "something_changed": "Something changed since that ticket, so here's a new one.",
    "already_ordered": "That ticket was already ordered, as {order_id}.",
    # Why there is none. The capitals are the codes that the server refuses with.
    "CART_EMPTY": "Your cart is empty, so there's nothing to order. What would you like?",
    "RESTAURANT_CLOSED": (
        "That restaurant has closed, so nothing was ordered. Want me to look for something similar?"
    ),
    "OUT_OF_DELIVERY_AREA": (
        "That restaurant doesn't deliver to your address any more, so nothing was ordered. Want me"
        " to look closer to you?"
    ),
    "ALLERGEN_CONFLICT": (
        "Something in the cart isn't safe for you, so nothing was ordered. Shall I swap it?"
    ),
    "DIET_CONFLICT": (
        "Something in the cart doesn't fit your diet, so nothing was ordered. Shall I swap it?"
    ),
    "cannot_order": (
        "The cart no longer fits what you asked for, so nothing was ordered. What should I change?"
    ),
    # Other questions and refusals.
    "cannot_help": "Sorry, I can't help with that. Hungry for anything?",
    "misfit_one": (
        "{names} doesn't fit what you've told me. Shall I swap that for something that does?"
    ),
    "misfit_many": (
        "{names} don't fit what you've told me. Shall I swap that for something that does?"
    ),
    "cart_has": "Your cart has {dishes}. Shall I check it for you, or would you like a change?",
    "nothing_yet": (
        "I haven't found the right dish yet. Which dish or cuisine would you like instead?"
    ),
    "in_english": (
        "I couldn't read {names}, and I don't want to miss an allergy or your diet. What is it in"
        " English?"
    ),
    # Errors.
    "limit_user": "You've used all of Genie's help for today. It resets at midnight.",
    "limit_ip": ("Genie has had a lot of requests from your network today. It resets at midnight."),
    "limit_site": "Genie has served all it can today. It's back after midnight.",
    "cart_is_safe": "Your cart is safe.",
    "lost_thought": ("I lost my train of thought. Your cart is safe, so please send that again."),
    "resting": "Genie's chat is resting right now. Your cart is safe.",
    "resting_with_ticket": (
        "Genie's chat is resting right now. Your cart is safe, and the order button on your ticket"
        " still works."
    ),
    "too_long": "That took too long, so I stopped. Please send it again.",
    "no_kitchen": "I can't reach the kitchen right now. Please try again in a moment.",
    "our_fault": "Something went wrong on our side. Please try again.",
    # Kitchen steps, while they run and once they are done.
    "searching_for": "Searching for {wanted}",
    "searching": "Searching for dishes that fit",
    "reading_menu": "Reading a menu",
    "adding": "Checking a dish and adding it",
    "changing_cart": "Changing the cart",
    "looking_at_cart": "Looking at the cart",
    "checking_order": "Checking the whole order and pricing it",
    "placing": "Placing the order",
    "tracking": "Checking on the order",
    "cancelling": "Cancelling the order",
    "noting_limits": "Noting your limits",
    "working": "Working on it",
    "found_none": "Nothing in {city} fits that",
    "found_one": "Looked at 1 place in {city} that fits",
    "found_many": "Looked at {count} places in {city} that fit",
    "read_menu": "Read the menu at {place}",
    "added_before": "{dish} was already added",
    "added": "Added {dish}",
    "changed_before": "The cart already had that change",
    "cart_is_now": "Cart is now {total}",
    "cart_is": "Cart is {total}",
    "checked": "Every check ran. The total is {total}",
    "placed_step": "Placed order {order_id}",
    "order_status": "Order is {status}",
    "cancelled": "Order cancelled",
    "no_limits": "No limits for this chat",
    "limits": "Limits for this chat: {limits}",
    "limit_diet": "{diet} food",
    "limit_avoid": "no {name}",
    "limit_total": "under {amount}",
    "limit_each": "under {amount} each",
    "limit_minutes": "within {minutes} min",
    # Steps that were refused.
    "failed_ALLERGEN_CONFLICT": "Not safe for you, so it stays out",
    "failed_DIET_CONFLICT": "Doesn't fit your diet, so it stays out",
    "failed_CHAT_LIMIT": "Breaks what you asked for in this chat",
    "failed_NOT_IN_ENGLISH": "One word wasn't clear, so it has to be in English",
    "failed_ALREADY_ADDED": "One like that was already added",
    "failed_OVER_CHAT_LIMIT": "Over your limit, so nothing changed",
    "failed_OVER_MAX_TOTAL": "Over your limit, so nothing changed",
    "failed_RESTAURANT_CLOSED": "That restaurant is closed",
    "failed_OUT_OF_DELIVERY_AREA": "That restaurant doesn't deliver to you",
    "failed_CART_RESTAURANT_MISMATCH": "The cart holds another restaurant's food",
    "failed_CART_EMPTY": "The cart is empty",
    "failed_CONFIRMATION_EXPIRED": "The ticket ran out of time",
    "failed_CONFIRMATION_STALE": "The cart or address changed since the ticket",
    "failed_CONFIRMATION_USED": "This ticket was already ordered",
    "failed_CANCEL_NOT_ALLOWED": "Too late to cancel",
    "failed_CANCEL_NOT_ASKED": "You didn't ask to cancel",
    "failed": "That didn't work",
}


class Words:
    def __init__(self, lines: dict[str, str]) -> None:
        self.lines = lines

    def __call__(self, line: str, **values: Any) -> str:
        return self.lines[line].format(**values)

    def list(self, names: Collection[str], last: str = "and") -> str:
        *first, final = names
        return f"{', '.join(first)} {self(last)} {final}" if first else final


ENGLISH = Words(ENGLISH_LINES)
