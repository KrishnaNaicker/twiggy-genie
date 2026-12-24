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
from app.agent.words import ENGLISH, Words
from app.domain.allergens import SYNONYMS, lookup
from app.domain.chat_limits import ChatLimits, allergens_to_point_out
from app.domain.consent import is_clear_yes, is_order_command
from app.domain.guardrails import HIGH_VALUE_TOTAL, FoodRules, add_avoided
from app.domain.hindi import to_latin
from app.domain.money import rupees

STAMPED_DIETS = {"veg", "jain", "eggetarian"}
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
    words: Words = ENGLISH,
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
        stamps=build_stamps(ticket, profile, limits, unverified, words),
        needs=build_needs(preview, profile["budget"], unverified, words),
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
    ticket: Ticket,
    profile: dict[str, Any],
    limits: ChatLimits,
    unverified: list[str],
    words: Words,
) -> list[Stamp]:
    """Stamp what was asked for. A preview only exists once all of these checks have passed."""
    rules = all_food_rules(profile, limits)
    stamps = []
    if rules.diet in STAMPED_DIETS:
        stamps.append(passed("diet", words(rules.diet), words("every_dish")))
    for allergen in rules.allergens:
        # "Bina peanut" needs no plural.
        name = PLURAL_ALLERGENS.get(allergen, allergen) if words is ENGLISH else allergen
        label = words("no_allergen", name=name.replace("_", " "))
        stamps.append(passed(allergen, label, words("none_listed")))
    if limits.max_total is not None:
        label = words("under", amount=rupees(limits.max_total))
        spare = words("rupees_to_spare", amount=rupees(limits.max_total - ticket.total))
        stamps.append(passed("max_total", label, spare))
    if limits.max_dish_price is not None:
        label = words("under_each", amount=rupees(limits.max_dish_price))
        stamps.append(passed("max_dish_price", label, words("every_dish")))
    if limits.max_eta_minutes is not None and ticket.eta_minutes is not None:
        label = words("minutes", minutes=limits.max_eta_minutes)
        spare = words("minutes_to_spare", minutes=limits.max_eta_minutes - ticket.eta_minutes)
        stamps.append(passed("max_eta_minutes", label, spare))
    for allergen in unverified:
        stamps.append(
            Stamp(
                id=allergen,
                label=words("no_allergen", name=allergen),
                confirmed=False,
                detail=words("menu_does_not_say"),
            )
        )
    return stamps


def passed(name: str, label: str, detail: str) -> Stamp:
    return Stamp(id=name, label=label, confirmed=True, detail=detail)


def all_food_rules(profile: dict[str, Any], limits: ChatLimits) -> FoodRules:
    everything = ChatLimits(diet=profile["diet"]).tighten(diet=limits.diet)
    diet_only = FoodRules(everything.food_rules.diet, [], [])
    return add_avoided(diet_only, [*profile["allergens"], *limits.avoid])


def build_needs(
    preview: dict[str, Any], budget: int, unverified: list[str], words: Words
) -> list[Need]:
    total = rupees(preview["total"])
    limit = rupees(HIGH_VALUE_TOTAL)
    texts: dict[NeedId, str] = {
        "HIGH_VALUE": words("fine_with_high_value", total=total, limit=limit),
        "OVER_BUDGET": words("fine_with_budget", total=total, budget=rupees(budget)),
    }
    needs = [
        Need(id=name, text=text) for name, text in texts.items() if name in preview["requires_ack"]
    ]
    if unverified:
        line = "understand_one" if len(unverified) == 1 else "understand_many"
        text = words(line, names=words.list(unverified))
        needs.append(Need(id="UNVERIFIED_ALLERGENS", text=text))
    return needs


def may_say(order: PendingOrder, message: str) -> bool:
    """Refuse the model's own words about safety while the ticket itself warns about an allergen.

    It once called a dish safe from sesame right above a ticket that said "Not confirmed: sesame".
    """
    said = to_latin(message).lower()
    mentioned = [name for dish in order.preview.mentioned_allergens for name in dish.allergens]
    if not order.unverified and not mentioned:
        return True
    names = "|".join(re.escape(name) for name in mentioned) or "allergens?"
    hinglish = "|".join(
        word
        for word in SYNONYMS
        if {found.replace("_", " ") for found in lookup(word)} & {*mentioned}
    )
    claims = (
        rf"\bsafe|\ballerg|\bfree\b|\b(?:no|without|bina) (?:any )?(?:{names})"
        rf"|\b(?:{hinglish or names})s? (?:(?:bilkul |bhi )?(?:nahi|nahin|nhi)|ke bina)\b"
    )
    unsure = any(allergen.lower() in said for allergen in order.unverified)
    return not unsure and re.search(claims, said) is None


def amount_over_budget(order: PendingOrder) -> int:
    return max(0, order.preview.total - order.budget)


def ask_to_place(order: PendingOrder, words: Words = ENGLISH) -> str:
    preview = order.preview
    parts = [
        words(
            "ticket",
            ticket=describe_ticket(preview.cart, words),
            total=rupees(preview.total),
            minutes=preview.cart.eta_minutes,
            address=preview.delivery_address,
        )
    ]
    if excess := amount_over_budget(order):
        parts.append(words("over_by", excess=rupees(excess), budget=rupees(order.budget)))
    if order.unverified:
        parts.append(words("not_confirmed", names=words.list(order.unverified)))
    for dish in preview.mentioned_allergens:
        parts.append(words("contains", dish=dish.name, names=words.list(dish.allergens)))
    return " ".join([*parts, words("shall_i_order")])


def ask_about_needs(order: PendingOrder, needs: Collection[Need], words: Words = ENGLISH) -> str:
    """Name everything still open in one question, so chat never takes more than two yeses."""
    names = {need.id for need in needs}
    total = rupees(order.preview.total)
    over = []
    if "HIGH_VALUE" in names:
        over.append(words("above", limit=rupees(HIGH_VALUE_TOTAL)))
    if "OVER_BUDGET" in names:
        over.append(words("over_budget", budget=rupees(order.budget)))
    parts = [words("order_is", total=total, reasons=f" {words('and')} ".join(over))] if over else []
    if "UNVERIFIED_ALLERGENS" in names:
        parts.append(words("cannot_confirm", names=words.list(order.unverified, "or")))
    return " ".join([*parts, words("order_anyway", total=total)])


def ask_for_english(unread: Collection[str], words: Words = ENGLISH) -> str:
    return words("in_english", names=words.list([f"“{word}”" for word in unread]))


def ask_how_to_go_on(cart: dict[str, Any], misfits: Collection[str], words: Words = ENGLISH) -> str:
    """Pick a question from what is in the cart, for when the model had nothing to say."""
    if misfits:
        line = "misfit_one" if len(misfits) == 1 else "misfit_many"
        return words(line, names=words.list(misfits))
    if cart["lines"]:
        dishes = [f"{line['quantity']} {line['name']}" for line in cart["lines"]]
        return words("cart_has", dishes=words.list(dishes))
    return words("nothing_yet")


def confirm_placed(placed: dict[str, Any], cart: Ticket, words: Words = ENGLISH) -> str:
    return words(
        "placed",
        ticket=describe_ticket(cart, words),
        total=rupees(placed["total"]),
        minutes=placed["eta_minutes"],
        address=placed["delivery_address"],
        order_id=placed["order_id"],
    )


def describe_ticket(cart: Ticket, words: Words) -> str:
    dishes = [f"{line.quantity} {line.name}" for line in cart.lines]
    return words("dishes_from", dishes=words.list(dishes), place=cart.restaurant_name)
