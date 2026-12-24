"""The preview waiting for a yes, and the words that ask for it.

Code writes these questions, so a yes always answers exactly what was asked and every amount and
allergen in them is real.
"""

import re
from collections.abc import Collection, Sequence
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.agent.events import MentionedAllergens, Need, NeedId, PreviewEvent, Stamp, Ticket
from app.domain.chat_limits import ChatLimits, allergens_to_point_out
from app.domain.consent import is_clear_yes, is_order_command
from app.domain.guardrails import HIGH_VALUE_TOTAL, FoodRules, add_avoided
from app.domain.money import rupees

DIET_LABELS = {"veg": "Veg", "jain": "Jain", "eggetarian": "Eggetarian"}
# The website words its "not checked yet" marks the same way.
PLURAL_ALLERGENS = {"peanut": "peanuts", "tree_nut": "tree nuts", "egg": "eggs"}
SERVER_NEEDS: set[NeedId] = {"HIGH_VALUE", "OVER_BUDGET"}


class PendingOrder(BaseModel):
    preview: PreviewEvent
    budget: int
    unverified: list[str]
    # The profile it was checked against. Tickets saved before this was kept have none.
    profile: dict[str, Any] = {}
    # The first yes was given and the question about the open needs was asked.
    asked_needs: bool = False
    # Genie's question was the last thing said, so a plain "ok" can only be about the order.
    just_asked: bool = True

    def accepts(self, message: str) -> bool:
        return is_clear_yes(message) if self.just_asked else is_order_command(message)

    def reset(self) -> None:
        """The talk moved on, so earlier yeses no longer count."""
        self.asked_needs = False
        self.just_asked = False

    def expired(self, now: datetime) -> bool:
        return self.preview.expires_at <= now

    def open_needs(self, accepted: Collection[str]) -> list[Need]:
        return [need for need in self.preview.needs if need.id not in accepted]

    @property
    def acknowledge(self) -> list[str]:
        """The needs the MCP server also knows. Unconfirmed allergens are Genie's own rule."""
        return [need.id for need in self.preview.needs if need.id in SERVER_NEEDS]


def build_pending_order(
    preview: dict[str, Any],
    cart: dict[str, Any],
    profile: dict[str, Any],
    limits: ChatLimits,
    said: Sequence[str] = (),
) -> PendingOrder:
    """Describe a preview. said holds everything the user wrote in this chat."""
    unverified: list[str] = preview["unverified_allergens"]
    ticket = Ticket.model_validate(cart)
    event = PreviewEvent(
        confirmation_id=preview["confirmation_id"],
        expires_at=preview["expires_at"],
        cart=ticket,
        delivery_address=preview["delivery_address"],
        total=preview["total"],
        stamps=build_stamps(ticket, profile, limits, unverified),
        needs=build_needs(preview, profile["budget"], unverified),
        mentioned_allergens=find_mentioned(ticket, said),
    )
    return PendingOrder(
        preview=event, budget=profile["budget"], unverified=unverified, profile=profile
    )


def find_mentioned(ticket: Ticket, said: Sequence[str]) -> list[MentionedAllergens]:
    """Find what the user named but nobody saved as a limit. A saved one never gets this far."""
    mentioned = []
    for line in ticket.lines:
        named = allergens_to_point_out(line.name, said)
        found = [allergen.replace("_", " ") for allergen in line.allergens if allergen in named]
        if found:
            mentioned.append(
                MentionedAllergens(dish_id=line.dish_id, name=line.name, allergens=found)
            )
    return mentioned


def lacks_a_warning(order: PendingOrder, said: Sequence[str]) -> bool:
    """Say whether the user named an allergen in it after the ticket was shown."""
    return find_mentioned(order.preview.cart, said) != order.preview.mentioned_allergens


def build_stamps(
    ticket: Ticket, profile: dict[str, Any], limits: ChatLimits, unverified: list[str]
) -> list[Stamp]:
    """Stamp what was asked for. A preview only exists once all of these checks have passed."""
    rules = all_food_rules(profile, limits)
    stamps = []
    if rules.diet in DIET_LABELS:
        stamps.append(passed("diet", DIET_LABELS[rules.diet], "Every dish"))
    for allergen in rules.allergens:
        label = f"No {PLURAL_ALLERGENS.get(allergen, allergen)}"
        stamps.append(passed(allergen, label, "None listed"))
    if limits.max_total is not None:
        spare = limits.max_total - ticket.total
        stamps.append(
            passed("max_total", f"Under {rupees(limits.max_total)}", f"{rupees(spare)} to spare")
        )
    if limits.max_dish_price is not None:
        label = f"Under {rupees(limits.max_dish_price)} each"
        stamps.append(passed("max_dish_price", label, "Every dish"))
    if limits.max_eta_minutes is not None and ticket.eta_minutes is not None:
        spare = limits.max_eta_minutes - ticket.eta_minutes
        label = f"{limits.max_eta_minutes} min"
        stamps.append(passed("max_eta_minutes", label, f"{spare} min to spare"))
    for allergen in unverified:
        stamps.append(
            Stamp(
                id=allergen,
                label=f"No {allergen}",
                confirmed=False,
                detail="This menu doesn't say. Ask the restaurant first.",
            )
        )
    return stamps


def passed(name: str, label: str, detail: str) -> Stamp:
    return Stamp(id=name, label=label, confirmed=True, detail=detail)


def all_food_rules(profile: dict[str, Any], limits: ChatLimits) -> FoodRules:
    everything = ChatLimits(diet=profile["diet"]).tighten(diet=limits.diet)
    diet_only = FoodRules(everything.food_rules.diet, [], [])
    return add_avoided(diet_only, [*profile["allergens"], *limits.avoid])


def build_needs(preview: dict[str, Any], budget: int, unverified: list[str]) -> list[Need]:
    fine = f"I'm fine with {rupees(preview['total'])}, which is"
    texts: dict[NeedId, str] = {
        "HIGH_VALUE": f"{fine} above {rupees(HIGH_VALUE_TOTAL)}",
        "OVER_BUDGET": f"{fine} over my {rupees(budget)} budget",
    }
    needs = [
        Need(id=name, text=text) for name, text in texts.items() if name in preview["requires_ack"]
    ]
    if unverified:
        verb = "isn't" if len(unverified) == 1 else "aren't"
        text = f"I understand {join_words(unverified, 'and')} {verb} confirmed"
        needs.append(Need(id="UNVERIFIED_ALLERGENS", text=text))
    return needs


def may_say(order: PendingOrder, message: str) -> bool:
    """Refuse the model's own words about safety while the ticket itself warns about an allergen.

    It once called a dish safe from sesame right above a ticket that said "Not confirmed: sesame".
    """
    said = message.lower()
    mentioned = [name for dish in order.preview.mentioned_allergens for name in dish.allergens]
    if not order.unverified and not mentioned:
        return True
    names = "|".join(re.escape(name) for name in mentioned) or "allergens?"
    claims = rf"\bsafe|\ballerg|\bfree\b|\b(?:no|without|bina) (?:any )?(?:{names})"
    unsure = any(allergen.lower() in said for allergen in order.unverified)
    return not unsure and re.search(claims, said) is None


def amount_over_budget(order: PendingOrder) -> int:
    return max(0, order.preview.total - order.budget)


def ask_to_place(order: PendingOrder) -> str:
    preview = order.preview
    excess = amount_over_budget(order)
    over = f" This is {rupees(excess)} over your {rupees(order.budget)} budget." if excess else ""
    unsure = (
        f" Not confirmed: {join_words(order.unverified, 'and')}. The menu doesn't say."
        if order.unverified
        else ""
    )
    contains = "".join(
        f" {dish.name} contains {join_words(dish.allergens, 'and')}, which you mentioned."
        for dish in preview.mentioned_allergens
    )
    return (
        f"{describe_ticket(preview.cart)}. That's {rupees(preview.total)}, about"
        f" {preview.cart.eta_minutes} minutes to {preview.delivery_address}."
        f"{over}{unsure}{contains} Shall I place the order?"
    )


def ask_about_needs(order: PendingOrder, needs: Collection[Need]) -> str:
    """Name everything still open in one question, so chat never takes more than two yeses."""
    names = {need.id for need in needs}
    total = f"{rupees(order.preview.total)}"
    over = []
    if "HIGH_VALUE" in names:
        over.append(f"above {rupees(HIGH_VALUE_TOTAL)}")
    if "OVER_BUDGET" in names:
        over.append(f"over your {rupees(order.budget)} budget")
    parts = [f"This order is {total}, which is {' and '.join(over)}."] if over else []
    if "UNVERIFIED_ALLERGENS" in names:
        words = join_words(order.unverified, "or")
        parts.append(f"I can't confirm it's free of {words}, because the menu doesn't say.")
    return f"{' '.join(parts)} Place it for {total} anyway?"


def ask_for_english(words: Collection[str]) -> str:
    quoted = join_words([f"“{word}”" for word in words], "and")
    return (
        f"I couldn't read {quoted}, and I don't want to miss an allergy or your diet. What is it"
        " in English?"
    )


def ask_how_to_go_on(cart: dict[str, Any], misfits: Collection[str]) -> str:
    """Pick a question from what is in the cart, for when the model had nothing to say."""
    if misfits:
        verb = "doesn't" if len(misfits) == 1 else "don't"
        names = join_words(misfits, "and")
        return f"{names} {verb} fit what you've told me. Shall I swap that for something that does?"
    if cart["lines"]:
        dishes = join_words([f"{line['quantity']} {line['name']}" for line in cart["lines"]], "and")
        return f"Your cart has {dishes}. Shall I check it for you, or would you like a change?"
    return "I haven't found the right dish yet. Which dish or cuisine would you like instead?"


def confirm_placed(placed: dict[str, Any], cart: Ticket) -> str:
    return (
        f"Order placed. {describe_ticket(cart)}, {rupees(placed['total'])}, about"
        f" {placed['eta_minutes']} minutes to {placed['delivery_address']}. Your order id is"
        f" {placed['order_id']}. You can cancel until the kitchen starts cooking."
    )


def describe_ticket(cart: Ticket) -> str:
    dishes = [f"{line.quantity} {line.name}" for line in cart.lines]
    return f"{join_words(dishes, 'and')} from {cart.restaurant_name}"


def join_words(words: Collection[str], last: str) -> str:
    *first, final = words
    return f"{', '.join(first)} {last} {final}" if first else final
