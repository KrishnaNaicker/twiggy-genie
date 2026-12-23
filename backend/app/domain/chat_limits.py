"""Limits the user sets in one chat, such as "no dairy today" or "under 350".

Diet and allergies can only get stricter. Prices and times can change, but only on the user's word.
"""

import re
from collections.abc import Iterable
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.domain.allergens import lookup, meaningful_words, normalise_allergens, word_forms
from app.domain.guardrails import FoodRules
from app.domain.negative_search import find_avoided

type Diet = Literal["nonveg", "eggetarian", "veg", "jain"]
type NumberLimit = Literal["max_total", "max_dish_price", "max_eta_minutes"]

# From the loosest to the strictest.
DIETS: tuple[Diet, ...] = ("nonveg", "eggetarian", "veg", "jain")
NUMBER_LIMITS: tuple[NumberLimit, ...] = ("max_total", "max_dish_price", "max_eta_minutes")

# A number this small after "under" is more likely a count or a spice level than rupees.
SMALLEST_BARE_PRICE = 50


class ChatLimits(BaseModel):
    model_config = ConfigDict(frozen=True)

    diet: Diet | None = None
    avoid: list[str] = []
    max_total: int | None = None
    max_dish_price: int | None = None
    max_eta_minutes: int | None = None

    def tighten(self, *, diet: Diet | None = None, avoid: Iterable[str] = ()) -> "ChatLimits":
        """Add food rules. A looser diet, or a shorter list, changes nothing."""
        diets = [known for known in (self.diet, diet) if known is not None]
        known, custom = normalise_allergens([*self.avoid, *avoid])
        return self.model_copy(
            update={
                "diet": max(diets, key=DIETS.index) if diets else None,
                "avoid": [*known, *(word for word in custom if word not in known)],
            }
        )

    def with_number(self, name: NumberLimit, value: int | None) -> "ChatLimits":
        return self.model_copy(update={name: value})

    def merge(self, said: "ChatLimits") -> "ChatLimits":
        """Apply what the user just said: food rules add up, and new numbers replace old ones."""
        merged = self.tighten(diet=said.diet, avoid=said.avoid)
        numbers = {name: getattr(said, name) for name in NUMBER_LIMITS}
        return merged.model_copy(
            update={name: value for name, value in numbers.items() if value is not None}
        )

    @property
    def food_rules(self) -> FoodRules:
        known, custom = normalise_allergens(self.avoid)
        return FoodRules(self.diet or DIETS[0], known, custom)


CURRENCY = r"(?:₹|rs\.?|inr)"
AMOUNT = rf"(?P<symbol>{CURRENCY})?\s*(?P<number>\d[\d,]*(?:\.\d+)?)(?P<thousands>k\b)?"
OTHER_UNITS = (
    r"(?!\d|\s*(?:min|hour|hr|km|star|cal|gram|plate|people|person|piece|pcs|portion|spice|%))"
)
AT_MOST = (
    r"(?:under|below|within|(?<!no )(?<!not )less than|cheaper than|(?:no|not) more than|up ?to"
    r"|at most|max(?:imum)?(?: of)?|budget(?: is| of)?)"
)
PER_DISH = r"\s*(?:rupees|rs\.?)?\s*(?:each|apiece|(?:per|a|ek|har) (?:plate|dish|item|piece))\b"
PER_PERSON = r"\s*(?:rupees|rs\.?)?\s*(?:per|a) (?:person|head)\b"
PRICES = (
    re.compile(rf"\b{AT_MOST}\s*{AMOUNT}{OTHER_UNITS}"),
    re.compile(rf"{AMOUNT}\s*(?:rupees|rs\.?)?\s*(?:ke andar|se kam|ke neeche|tak)\b"),
)
# "Not under 350" and "nothing under 200" ask for at least that much.
NOT_A_MOST = re.compile(
    r"\b(?:not|nothing|never|no"
    r"|(?:don'?t|do not|not) (?:want|like|need|show|show me|give me|get me)"
    r" (?:anything|something|dishes|food|stuff))\s+$"
)
NOT_A_MOST_AFTER = re.compile(r"\s*(?:rupees|rs\.?|\w*min\w*)?\s*(?:nahi|nahin|nhi|mat)\b")
EACH_BEFORE = re.compile(r"\b(?:each|every|per)\b(?:(?!\band\b)[^.,;]){0,20}$")
MINUTES = (
    re.compile(rf"\b(?:in|{AT_MOST})\s*(\d+)\s*-?min"),
    re.compile(r"\b(\d+)\s*min\w*\s+(?:mein|me|max|tak|ke andar|se kam|or less)\b"),
)
HOURS = (
    (re.compile(rf"\b(?:in|{AT_MOST}) half an hour\b"), 30),
    (re.compile(rf"\b(?:in|{AT_MOST}) (?:an|one|1) (?:hour|hr)\b"), 60),
)
DIET = re.compile(
    r"\b(?:i'?m|i am|we'?re|we are|main|hum|pure|strictly)\s+(?:a\s+|pure\s+|strictly\s+)*"
    r"(?P<diet>eggetarian|veg|vegetarian|jain)\b"
    r"|\b(?P<only>eggetarian|veg|vegetarian|jain)\s+only\b"
)
DENIED_BEFORE = re.compile(r"\b(?:non|not|never|no longer|(?:is|are|do|does)n'?t)\s+(?:\w+\s+)?$")
DENIED_AFTER = re.compile(r"\s+(?:\w+\s+)?(?:nahi|nahin|nhi|mat)\b")

CLAUSE = re.compile(r"[^,.;!?\n]+[,.;!?\n]*")
# "Do" alone is no sign of a question, because it is also Hindi for two.
STARTS_A_QUESTION = re.compile(
    r"\s*(?:and |but |so |ok |oh )?(?:(?:is|are|does|has)(?:n'?t)?|was|were|have|kya"
    r"|do (?:you|they|these|those|the))\b"
)
ENDS_A_QUESTION = re.compile(r"\bkya\W*$|\?\W*$")
# "Do you have anything without nuts?" asks for food, so what it leaves out still counts.
ASKS_FOR_FOOD = re.compile(
    r"\b(?:anything|something|any|some|get|show|find|suggest|order|what|which|kuch|koi)\b"
)
ABOUT_ONE_DISH = re.compile(r"\b(?:in|inside) (?:it|this|that|them|there)\b|\b(?:is|us)mei?n?\b")
EATS_EGG = re.compile(r"\beggs?\b[^.,;]*\b(?:ok|okay|fine|allowed)\b|\beat eggs?\b")

# Words for the allergen itself. "No paneer" is about a dish, and mustn't rule out all dairy.
ALLERGEN_WORDS = {
    *("dairy", "milk", "lactose", "gluten", "wheat", "soy", "soya", "egg", "shellfish"),
    *("peanut", "groundnut", "nut", "treenut", "cashew", "almond"),
    *("prawn", "shrimp", "crab", "seafood"),
    *("doodh", "anda", "moongphali", "singdana", "kaju", "badam", "jhinga"),
}
ENDS_THE_LIST = {
    *("under", "below", "within", "less", "up", "upto", "max", "at", "around"),
    *("today", "tonight", "now", "i", "im", "we", "my", "this", "that", "because", "since", "as"),
}
NOT_ALLERGIC = re.compile(r"\b(?:not|no longer|isn'?t|aren'?t|never) allergic\b")
NO_AS_AN_ANSWER = re.compile(r"\b(?:no|nahi|nope)\s*[,.!;]")
# "Bina doodh aur anda", "doodh ya anda nahi". "Sirf anda nahi" means "not only egg".
HINGLISH_LIST = r"(\w+(?: (?:aur|ya|and|or) \w+)*)"
HINGLISH_AVOIDED = (
    re.compile(rf"\bbina {HINGLISH_LIST}"),
    re.compile(rf"(?<!\bsirf )(?<!\bbas )\b{HINGLISH_LIST} (?:nahi|nahin|nhi|mat)\b"),
)
HINGLISH_AND = re.compile(r" (?:aur|ya|and|or) ")

NO_LIMIT = re.compile(
    r"\b(?:no|any|forget|remove|drop|ignore|without|lift)\b.{0,20}"
    r"\b(?:limit|budget|price|cost|time|rush|hurry)\b"
    r"|\b(?:price|money|cost|budget|time)\b.{0,10}\b(?:doesn'?t|does not|no) matter"
    r"|\bnot in a (?:rush|hurry)\b"
)


def find_limits(message: str) -> ChatLimits:
    """Read the limits written in common ways, in case the model doesn't pass them on."""
    text = message.lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
    max_total, max_dish_price = find_prices(text)
    return ChatLimits(
        diet=find_diet(text),
        avoid=find_allergens(text),
        max_total=max_total,
        max_dish_price=max_dish_price,
        max_eta_minutes=find_minutes(text),
    )


def find_prices(text: str) -> tuple[int | None, int | None]:
    """Return the limit for the whole order, then the limit for one dish."""
    whole_order = one_dish = None
    for pattern in PRICES:
        for match in pattern.finditer(text):
            amount = read_amount(match["number"], match["thousands"])
            rest = text[match.end() :]
            if turned_around(text, match):
                continue
            if re.match(PER_PERSON, rest) or (
                match["symbol"] is None and amount < SMALLEST_BARE_PRICE
            ):
                continue
            if re.match(PER_DISH, rest) or EACH_BEFORE.search(text[: match.start()]):
                one_dish = amount
            else:
                whole_order = amount
    return whole_order, one_dish


def read_amount(number: str, thousands: str | None) -> int:
    return int(float(number.replace(",", "")) * (1000 if thousands else 1))


def turned_around(text: str, match: re.Match[str]) -> bool:
    """Say whether a "not" makes this the opposite of a maximum."""
    before, after = text[: match.start()], text[match.end() :]
    return NOT_A_MOST.search(before) is not None or NOT_A_MOST_AFTER.match(after) is not None


def find_minutes(text: str) -> int | None:
    for pattern in MINUTES:
        match = pattern.search(text)
        if match and not turned_around(text, match):
            return int(match[1]) or None
    for pattern, minutes in HOURS:
        match = pattern.search(text)
        if match and not turned_around(text, match):
            return minutes
    return None


def is_question(clause: str) -> bool:
    return bool(STARTS_A_QUESTION.match(clause) or ENDS_A_QUESTION.search(clause))


def find_diet(text: str) -> Diet | None:
    """Read a diet the user states. "Is this veg only?" and "non-veg only" don't state one."""
    clauses = CLAUSE.findall(text.replace("-", " "))
    stated = "".join(clause for clause in clauses if not is_question(clause))
    match = DIET.search(stated)
    if (
        match is None
        or DENIED_BEFORE.search(stated[: match.start()])
        or DENIED_AFTER.match(stated[match.end() :])
    ):
        return None
    said = match["diet"] or match["only"]
    if said == "jain":
        return "jain"
    return "eggetarian" if said == "eggetarian" or EATS_EGG.search(text) else "veg"


def find_allergens(text: str) -> list[str]:
    if NOT_ALLERGIC.search(text):
        return []
    clauses = CLAUSE.findall(NO_AS_AN_ANSWER.sub(" ", text))
    text = "".join(clause for clause in clauses if not asks_about_a_dish(clause))
    things = find_avoided(" ".join(re.sub(r"[-_/]", " ", text).split()))
    things += [
        word
        for pattern in HINGLISH_AVOIDED
        for words in pattern.findall(text)
        for word in HINGLISH_AND.split(words)
    ]
    return list(dict.fromkeys(word for thing in things for word in leading_allergens(thing)))


def asks_about_a_dish(clause: str) -> bool:
    """Tell "is there no milk in it?" from "do you have anything with no milk?"."""
    return is_question(clause) and (
        ABOUT_ONE_DISH.search(clause) is not None or ASKS_FOR_FOOD.search(clause) is None
    )


def leading_allergens(thing: str) -> list[str]:
    """Take "dairy" from "dairy under 350", but nothing from "egg biryani" or "eggs are fine"."""
    found: list[str] = []
    for word in meaningful_words(thing):
        if lookup(word) and ALLERGEN_WORDS & word_forms(word):
            found.append(word)
        elif word in ENDS_THE_LIST:
            break
        else:
            return []
    return found


def numbers_in(message: str) -> set[int]:
    """List every number in a message, also counting "2k" as 2000 and "an hour" as 60."""
    text = message.lower()
    found = {
        read_amount(number, thousands)
        for number, thousands in re.findall(r"(\d[\d,]*(?:\.\d+)?)(k\b)?", text)
    }
    found |= {int(hours) * 60 for hours in re.findall(r"\b(\d{1,2}) ?(?:hours?|hrs?)\b", text)}
    if "half an hour" in text:
        found.add(30)
    elif re.search(r"\b(?:an|one) hour\b", text):
        found.add(60)
    return found


def drops_the_limit(message: str) -> bool:
    return NO_LIMIT.search(message.lower()) is not None


def asks_about_a_limit(text: str) -> bool:
    return "?" in text and "limit" in text.lower()
