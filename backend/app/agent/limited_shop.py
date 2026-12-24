"""The shop as one chat may use it: every search, cart change and preview obeys the chat's limits.

The MCP server already enforces the profile. This adds what the user said only in this chat, so
nothing depends on the model remembering it.
"""

from collections.abc import Iterable
from typing import Any, NamedTuple

from app.agent.redo import Redo
from app.agent.shop import ToolCaller, ToolFailure
from app.domain.chat_limits import ChatLimits, NumberLimit
from app.domain.guardrails import check_dish_for_user, whole_number
from app.domain.hindi import has_hindi, to_latin
from app.domain.money import rupees
from app.services.availability import HIDDEN_BY_FILTERS

MOST_RESULTS = 25


class Offer(NamedTuple):
    """A looser limit for the user to accept. None would remove the limit."""

    limit: NumberLimit
    value: int | None


class OverLimit(ToolFailure):
    """The change would break a price or time limit that the user is free to raise."""

    def __init__(self, message: str, offer: Offer) -> None:
        super().__init__("OVER_CHAT_LIMIT", message, {"limit": offer.limit, "needed": offer.value})
        self.offer = offer


class Dish(NamedTuple):
    """The facts about one dish, as a menu or search result gives them."""

    id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    eta_minutes: int

    @classmethod
    def read(cls, view: dict[str, Any]) -> "Dish":
        return cls(**{field: view[field] for field in cls._fields})


class LimitedShop:
    def __init__(self, shop: ToolCaller, limits: ChatLimits) -> None:
        self.shop = shop
        self.limits = limits
        # Set while a message that was cut off is tried again.
        self.redo: Redo | None = None
        self.menus: dict[str, dict[str, Any]] = {}
        self.ratings: dict[str, float] = {}

    async def search_restaurants(self, **wanted: Any) -> dict[str, Any]:
        limits = self.limits
        narrowed = wanted | {
            "avoid": [*in_english(as_words(wanted.get("avoid"))), *limits.avoid],
            "max_price": lowest(wanted.get("max_price"), limits.max_dish_price, limits.max_total),
            "max_eta_minutes": lowest(wanted.get("max_eta_minutes"), limits.max_eta_minutes),
        }
        if limits.diet in {"veg", "jain"}:
            narrowed["veg"] = True
        if limits.diet is not None:
            # The server doesn't know this chat's diet, so ask for more and drop what doesn't fit.
            narrowed["limit"] = MOST_RESULTS
        found = await self.shop.call("search_restaurants", **narrowed)
        self.ratings |= {match["id"]: match["rating"] for match in found["results"]}
        return self.keep_matches(found) if limits.diet is not None else found

    def keep_matches(self, found: dict[str, Any]) -> dict[str, Any]:
        # The server worked its hint out without this chat's diet, so the dish it says can be had
        # for a higher price may be one that this diet rules out. "Nobody sells it" holds for all.
        found = dict(found)
        if HIDDEN_BY_FILTERS in (found["availability"] or ""):
            found["availability"] = None
        if HIDDEN_BY_FILTERS in (found["empty_reason"] or ""):
            found["empty_reason"] = (
                f"Nothing fits these filters and the {self.limits.diet} diet set in this chat."
                " Nobody checked whether a higher limit would help, so don't offer one."
            )
        kept = []
        for match in found["results"]:
            dishes = [view for view in match["top_matches"] if not self.problems(Dish.read(view))]
            if dishes:
                kept.append(match | {"top_matches": dishes, "safe_dish_count": len(dishes)})
        if found["results"] and not kept:
            reason = f"Dishes matched, but none fits the {self.limits.diet} diet set in this chat."
            return found | {"results": [], "empty_reason": reason}
        return found | {"results": kept}

    async def get_menu(self, restaurant_id: Any = None, **_: Any) -> dict[str, Any]:
        menu = await self.load_menu(restaurant_id)
        return menu | {"dishes": [self.mark(view) for view in menu["dishes"]]}

    async def load_menu(self, restaurant_id: Any) -> dict[str, Any]:
        known_as = tidy_id(restaurant_id)
        if known_as not in self.menus:
            self.menus[known_as] = await self.shop.call("get_menu", restaurant_id=known_as)
        return self.menus[known_as]

    def mark(self, view: dict[str, Any]) -> dict[str, Any]:
        problems = self.problems(Dish.read(view))
        if not problems:
            return view
        reasons = list(dict.fromkeys([*view["blocked_reasons"], *problems]))
        return view | {"safe_for_you": False, "blocked_reasons": reasons}

    def problems(self, dish: Dish) -> list[str]:
        """Say why this chat's limits rule a dish out, or return nothing."""
        limits = self.limits
        problems = [conflict.reason for conflict in check_dish_for_user(dish, limits.food_rules)]
        price_limit = lowest(limits.max_dish_price, limits.max_total)
        if price_limit is not None and dish.price > price_limit:
            problems.append(
                f"It costs {rupees(dish.price)}, over this chat's {rupees(price_limit)} limit."
            )
        if limits.max_eta_minutes is not None and dish.eta_minutes > limits.max_eta_minutes:
            problems.append(
                f"It takes {dish.eta_minutes} minutes, over this chat's {limits.max_eta_minutes}"
                " minute limit."
            )
        return problems

    async def misfits(self, cart: dict[str, Any]) -> list[str]:
        """Name the dishes in the cart that break the profile or this chat's limits."""
        if not cart["lines"]:
            return []
        menu = await self.load_menu(cart["restaurant_id"])
        dishes = {view["id"]: Dish.read(view) for view in menu["dishes"]}
        return [
            line["name"]
            for line in cart["lines"]
            if not line["safe_for_you"] or self.problems(dishes[line["dish_id"]])
        ]

    async def add_to_cart(
        self,
        dish_id: Any = None,
        restaurant_id: Any = None,
        quantity: Any = 1,
        replace_cart: Any = False,
        **extra: Any,
    ) -> dict[str, Any]:
        dish_id, restaurant_id = tidy_id(dish_id), tidy_id(restaurant_id)
        dish = await self.find_dish(restaurant_id, dish_id)
        amount = whole_number(quantity)
        # Anything the menu or the numbers don't explain is left for the server to refuse.
        if dish is not None and amount is not None:
            cart = await self.view_cart()
            line = find_line(cart, dish_id)
            if self.redo is not None and line is not None:
                quantity = amount = self.redo.left_to_add(dish_id, amount)
                if amount == 0:
                    return {"cart": cart, "added": line, "already_done": True}
            elif self.redo is not None and (similar := self.redo.take_similar(dish.name)):
                raise ToolFailure(
                    "ALREADY_ADDED",
                    f"Nothing was added, because the try that was cut off already added {similar}."
                    " Keep that one. Only if the user asked for both, call this again.",
                )
            already = cart["total"] if cart["restaurant_id"] == restaurant_id else 0
            self.check([dish], total=already + dish.price * amount)
        return await self.shop.call(
            "add_to_cart",
            dish_id=dish_id,
            restaurant_id=restaurant_id,
            quantity=quantity,
            replace_cart=replace_cart,
            **extra,
        )

    async def update_cart_item(
        self, dish_id: Any = None, quantity: Any = None, **extra: Any
    ) -> dict[str, Any]:
        dish_id = tidy_id(dish_id)
        amount = whole_number(quantity)
        cart = await self.view_cart()
        line = find_line(cart, dish_id)
        current = line["quantity"] if line else 0
        if (
            self.redo is not None
            and amount is not None
            and self.redo.already_set(dish_id, current=current, wanted=amount)
        ):
            return {"cart": cart, "already_done": True}
        if line is not None and amount is not None and amount > line["quantity"]:
            dish = await self.find_dish(cart["restaurant_id"], dish_id)
            total = cart["total"] + line["unit_price"] * (amount - line["quantity"])
            self.check([dish] if dish else [], total=total)
        return await self.shop.call("update_cart_item", dish_id=dish_id, quantity=quantity, **extra)

    async def view_cart(self) -> dict[str, Any]:
        cart: dict[str, Any] = (await self.shop.call("view_cart"))["cart"]
        return cart

    async def preview_order(self) -> dict[str, Any]:
        cart = await self.view_cart()
        if cart["lines"]:
            in_cart = {line["dish_id"] for line in cart["lines"]}
            menu = await self.load_menu(cart["restaurant_id"])
            dishes = [Dish.read(view) for view in menu["dishes"] if view["id"] in in_cart]
            self.check(dishes, total=cart["total"])
        return await self.shop.call(
            "preview_order", avoid=self.limits.avoid, max_total=self.limits.max_total
        )

    async def find_dish(self, restaurant_id: Any, dish_id: Any) -> Dish | None:
        menu = await self.load_menu(restaurant_id)
        views = (view for view in menu["dishes"] if view["id"] == dish_id)
        return next((Dish.read(view) for view in views), None)

    def check(self, dishes: Iterable[Dish], *, total: int) -> None:
        """Refuse dishes or a total that break this chat's limits."""
        limits = self.limits
        dishes = list(dishes)
        for dish in dishes:
            if conflicts := check_dish_for_user(dish, limits.food_rules):
                reasons = " ".join(conflict.reason for conflict in conflicts)
                raise ToolFailure(
                    "CHAT_LIMIT",
                    f"{dish.name} breaks what the user asked for in this chat. {reasons} Nothing"
                    " was changed. Offer a dish that fits. This can't be loosened in chat.",
                )
        price = max((dish.price for dish in dishes), default=0)
        minutes = max((dish.eta_minutes for dish in dishes), default=0)
        if limits.max_dish_price is not None and price > limits.max_dish_price:
            raise over_limit(
                f"One plate is {rupees(price)}, over the user's {rupees(limits.max_dish_price)} per"
                " dish limit.",
                Offer("max_dish_price", price),
                f"{rupees(price)} per dish",
            )
        if limits.max_total is not None and total > limits.max_total:
            raise over_limit(
                f"The order would come to {rupees(total)}, over the user's"
                f" {rupees(limits.max_total)} limit.",
                Offer("max_total", total),
                rupees(total),
            )
        if limits.max_eta_minutes is not None and minutes > limits.max_eta_minutes:
            raise over_limit(
                f"It would take {minutes} minutes, over the user's {limits.max_eta_minutes} minute"
                " limit.",
                Offer("max_eta_minutes", minutes),
                f"{minutes} minutes",
            )

    async def describe_cart(self, cart: dict[str, Any]) -> dict[str, Any]:
        """Add what the website's ticket shows but the server's cart leaves out."""
        if not cart["lines"]:
            return cart | {"restaurant_rating": None}
        menu = await self.load_menu(cart["restaurant_id"])
        dishes = {view["id"]: view for view in menu["dishes"]}
        facts = ("veg_type", "spice_level", "allergens")
        lines = [
            line | {fact: dishes[line["dish_id"]][fact] for fact in facts} for line in cart["lines"]
        ]
        rating = self.ratings.get(cart["restaurant_id"])
        return cart | {"lines": lines, "restaurant_rating": rating}


def find_line(cart: dict[str, Any], dish_id: str) -> dict[str, Any] | None:
    return next((line for line in cart["lines"] if line["dish_id"] == dish_id), None)


def tidy_id(value: Any) -> str:
    """Read ids as forgivingly as the server does, or " d0001" would slip past these checks."""
    return value.strip().upper() if isinstance(value, str) else ""


def as_words(value: Any) -> list[str]:
    values = value if isinstance(value, list) else [value]
    return [word for word in values if isinstance(word, str)]


def in_english(avoid: Iterable[str]) -> list[str]:
    """Read what to avoid in Hindi script. Menus are in English, so an unknown word would match
    no dish, and nobody would notice.
    """
    words = [to_latin(word) for word in avoid]
    if unread := [word for word in words if has_hindi(word)]:
        raise ToolFailure(
            "NOT_IN_ENGLISH",
            f"Nothing was done, because menus are in English. Send this again with"
            f" {', '.join(unread)} in English. If you aren't sure what it is, ask the user.",
        )
    return words


def lowest(*values: Any) -> int | None:
    """Return the smallest whole number given, skipping anything that isn't one."""
    return min(
        (number for value in values if (number := whole_number(value)) is not None), default=None
    )


def over_limit(problem: str, offer: Offer, needed: str) -> OverLimit:
    return OverLimit(
        f"{problem} Nothing was changed. Pick something that fits, or if the user asked for exactly"
        f" this, say so and ask whether to raise the limit to {needed}.",
        offer,
    )
