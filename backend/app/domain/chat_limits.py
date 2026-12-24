"""Limits the user sets in one chat, such as "no dairy today" or "under 350".

Diet and allergies can only get stricter. Prices and times can change, but only on the user's word.
"""

import re
from collections.abc import Iterable
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.domain.allergens import lookup, meaningful_words, normalise_allergens, word_forms
from app.domain.guardrails import FoodRules
from app.domain.hindi import has_hindi, to_latin
from app.domain.negative_search import find_avoided
from app.domain.refusals import Refused, find_refused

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
        known, custom = normalise_allergens([*self.avoid, *map(to_latin, avoid)])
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
    r"\b(?:i'?m|i am|we'?re|we are|main|hum|pure|shuddh|sirf|strictly)"
    r"\s+(?:a\s+|pure\s+|shuddh\s+|strictly\s+)*"
    r"(?P<diet>eggetarian|veg|vegetarian|shakahari|jain)\b"
    r"|\b(?P<only>eggetarian|veg|vegetarian|jain)\s+only\b"
)
# "Hum log jain hain", "mera parivar veg hai". "Veg khana dikhao" only asks for a kind of food.
HINGLISH_DIET = re.compile(
    r"\b(?:(?:hum|main) (?:log|sab|toh?)|(?:mera|meri|hamara|hamari) (?:parivar|family))"
    r" (?:pure |shuddh )?(?P<diet>eggetarian|veg|vegetarian|shakahari|jain) (?:hai|hain|hoon)\b"
)
# "Main meat nahi khata", but not "yahan meat nahi hai".
NO_MEAT = re.compile(
    r"\b(?:non ?veg|meat|maans|gosht)"
    r"(?: (?:fish|machli|chicken|mutton|khana|kuch|main|bhi|bilkul|kha|khat[aei])){0,3}"
    r" (?:nahi|nahin|nhi|mat)(?: (?:kha|chahiye|sakt|hoon|hun|hu|dal|daal)\w*|\s*(?:$|[.,!]))"
)
# "Not veg only" denies it, but "not spicy veg only" doesn't.
DENIED_BEFORE = re.compile(
    r"\b(?:non|not|never|no longer|(?:is|are|do|does)n'?t)\s+"
    r"(?:(?:a|an|really|just|actually|fully|pure|strictly)\s+)*$"
)
DENIED_AFTER = re.compile(
    r"\s+(?:(?:hoon|hun|hu|hain|hai|khana|khata|khati|khate)\s+)?(?:nahi|nahin|nhi|mat)\b"
)

SENTENCE = re.compile(r"[^.;!?\n]+[.;!?\n]*")
CLAUSE = re.compile(r"[^,]+,*")
# "Is" and "do" are also Hindi, for this and two: "is baar no dairy", "do plate biryani".
STARTS_A_QUESTION = re.compile(
    r"\s*(?:and |but |so |ok |oh )?"
    r"(?:is(?:n'?t)?(?! (?:baar|bar|time|waqt|week|hafte)\b)|(?:are|does)(?:n'?t)?|was|were|kya"
    r"|(?:do|have) (?:you|they|these|those)|(?:do|has) (?:the|it|this|that))\b"
)
ENDS_WITH_KYA = re.compile(r"\bkya\W*$")
# "Do you have a dosa without nuts?" asks for food, so what it leaves out counts.
ASKS_FOR_FOOD = re.compile(
    r"\b(?:(?:can|could|may) (?:i|we|you)|(?:do|have) you (?:have|got|do|make|serve)(?! no\b)"
    r"|(?:is|are) there (?:an?|any|some)|i(?:'?d| would)? (?:want|need|like)|give me|gimme"
    r"|looking for|get|show|find|suggest|recommend|order|what|which|anything|something|any|some"
    r"|kuch|koi|chahiye|milega)\b"
)
# "Is there no milk in it?" asks about one dish, so it says nothing about what to leave out.
ABOUT_ONE_DISH = re.compile(
    r"\b(?:in|inside) (?:it|this|that|them|there)\b|\b(?:is|us)mei?n?\b|\bhai\W*$"
)
EATS_EGG = re.compile(r"\beggs?\b[^.,;]*\b(?:ok|okay|fine|allowed)\b|\beat eggs?\b")

# No menu tags these, so they are matched by the dish's name, and the ticket says "Not confirmed".
# English and Claude's own notes go through save_limits. This is for "til nahi" and "fish nahi".
UNTAGGED = {
    **{"fish": "fish", "machli": "fish", "machhli": "fish", "sesame": "sesame"},
    **{"coconut": "coconut", "nariyal": "coconut", "mustard": "mustard"},
}
# Words for the allergen itself. "No paneer" is about a dish, and mustn't rule out all dairy.
ALLERGEN_WORDS = {
    *("dairy", "milk", "lactose", "gluten", "wheat", "soy", "soya", "egg", "shellfish"),
    *("peanut", "groundnut", "nut", "treenut", "cashew", "almond"),
    *("walnut", "pistachio", "hazelnut", "pecan", "macadamia"),
    *("prawn", "shrimp", "crab", "seafood"),
    *("lobster", "squid", "oyster", "mussel", "clam", "scallop"),
    *("doodh", "anda", "ande", "anday", "moongphali", "singdana"),
    *("kaju", "badam", "akhrot", "pista", "jhinga"),
}
ENDS_THE_LIST = {
    *("under", "below", "within", "less", "up", "upto", "max", "at", "around"),
    *("today", "tonight", "now", "i", "im", "we", "my", "this", "that", "because", "since", "as"),
}
NO_ALLERGY = re.compile(
    r"\b(?:not|no longer|never|isn'?t|aren'?t) (?:\w+ )?allergic\b"
    r"|\bno (?:\w+ )?allerg(?:y|ies)\b(?! hai)"
    r"|\b(?:don'?t|do not|doesn'?t|never) have (?:an? |any )?(?:\w+ )?allerg"
    r"|\ballerg\w* (?:(?:hai|hain|bilkul|koi) )?(?:nahi|nahin|nhi)\b"
)
MY_ALLERGY = re.compile(r"\b(?:i|i'?m|my|we|our|mujhe|mere|meri|mera|hume|humein)\b.*\ballerg")
NO_AS_AN_ANSWER = re.compile(r"\b(?:no|nope)\s*[,.!;]")
# "Bina doodh aur anda", "doodh ya anda nahi". "Sirf anda nahi" means "not only egg".
HINGLISH_LIST = r"(\w+(?: (?:aur|ya|and|or) \w+)*)"
# "Peanut wala kuch nahi", "doodh mujhe bilkul nahi chahiye".
FILLERS = (
    r"(?:wal[aei]|cheese|cheez|kuch|koi|mujhe|humein|hume|main|bhi|bilkul|ekdum|kha|khat[aei])"
)
BEFORE_NAHI = rf"(?: {FILLERS}){{0,3}}"
# "Anda na ho to bhi chalega" means that egg is fine either way.
NO_MATTER = r" (?:(?:to|toh|phir|tab) )?(?:bhi )?(?:chalega|theek|chal jayega)\b"
HINGLISH_AVOIDED = (
    re.compile(rf"(?<!\bke )\bbina {HINGLISH_LIST}"),
    re.compile(rf"\b{HINGLISH_LIST} ke bina\b(?!{NO_MATTER})"),
    re.compile(rf"\b{HINGLISH_LIST} (?:ke (?:alawa|siwa) (?:kuch|sab)|chh?od ?(?:kar|ke))\b"),
    re.compile(
        rf"\bjis(?:me|mein) {HINGLISH_LIST} (?:ho|hai)\b[^.;!?]*\b(?:nahi|nahin|nhi|mat|na)\b"
    ),
    re.compile(rf"(?<!\bsirf )(?<!\bbas )\b{HINGLISH_LIST}{BEFORE_NAHI} (?:nahi|nahin|nhi|mat)\b"),
    re.compile(rf"\b{HINGLISH_LIST} na (?:da+l|de|ho|le|rakh)\w*\b(?!{NO_MATTER})"),
    re.compile(rf"\b{HINGLISH_LIST} avoid (?:kar|kijiye)\w*"),
)
# Split words, of which the patterns above would only see the second half.
HINGLISH_COMPOUNDS = (
    (re.compile(r"\bm(?:oo|u)ng (?:ph|f)ali\b"), "moongphali"),
    (re.compile(r"\b(?:dry ?fruits?|tree nuts?)\b"), "treenut"),
    (re.compile(r"\bsea food\b"), "seafood"),
    (re.compile(r"\bshell fish\b"), "shellfish"),
)
# "Doodh dahi ghee kuch nahi", a list without any "aur".
SPOKEN_LIST = re.compile(rf"((?:\w+ )*\w+?){BEFORE_NAHI} (?:nahi|nahin|nhi|mat)\b")
ENDS_IN_FILLERS = re.compile(rf"(?: {FILLERS})+$")
HINGLISH_AND = re.compile(r" (?:aur|ya|and|or) ")
# Whatever is named here is an allergy, so "paneer se allergy hai" does mean dairy.
ALLERGIES = (
    re.compile(rf"\b{HINGLISH_LIST} (?:se |ki |ka )?allerg(?:y|ies|ic)\b"),
    re.compile(r"\ballerg(?:y|ies|ic) to ([^.;!?]+)"),
)
HINGLISH_ALLERGIES = (
    re.compile(rf"\b{HINGLISH_LIST} (?:se|ki|ka) (?:\w+ ){{0,3}}?(?:allerg(?:y|ies|ic)|parhez)\b"),
    re.compile(rf"\ballerg(?:y|ic) hai {HINGLISH_LIST} (?:se|ki)\b"),
)
ALLERGY_LIST = re.compile(r",|&| (?:aur|ya|and|or) ")

NO_LIMIT = re.compile(
    r"\b(?:no|any|forget|remove|drop|ignore|without|lift)\b.{0,20}"
    r"\b(?:limit|budget|price|cost|time|rush|hurry)\b"
    r"|\b(?:price|money|cost|budget|time)\b.{0,10}\b(?:doesn'?t|does not|no) matter"
    r"|\bnot in a (?:rush|hurry)\b"
)


# All that a plain order says besides the dish. Any other word may be about what the dish does to
# someone, as in "egg fried rice gives me hives", and no list could hold all of those.
ORDER_WORDS = {
    *("a", "an", "the", "some", "one", "two", "three", "four", "five", "six", "seven", "eight"),
    *("nine", "ten", "eleven", "twelve", "dozen", "couple", "of", "more", "x"),
    *("small", "medium", "large", "big", "regular", "special", "combo", "half", "full"),
    *("plate", "plates", "portion", "portions", "bowl", "bowls", "serving", "servings"),
    *("i", "i'd", "i'll", "we", "we'd", "me", "us", "can", "could", "would", "want", "need"),
    *("like", "have", "take", "get", "give", "bring", "send", "order", "add", "for"),
    *("please", "pls", "plz", "thanks", "thank", "you", "hi", "hello", "hey", "genie", "now", "ok"),
    *("ek", "do", "teen", "char", "paanch", "mujhe", "hume", "humein", "chahiye", "dena", "dedo"),
    *("de", "lao", "mangwa", "mangao", "bhej", "kar", "karo", "kardo", "bhai", "zara"),
}


def find_limits(message: str) -> ChatLimits:
    """Read the limits written in common ways, in case the model doesn't pass them on."""
    text = to_latin(message).lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
    max_total, max_dish_price = find_prices(text)
    return ChatLimits(
        diet=find_diet(text),
        avoid=list(dict.fromkeys([*find_allergens(text), *read_hindi_refusals(message).allergies])),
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


def find_diet(text: str) -> Diet | None:
    """Read a diet the user states. "Is this veg only?" and "non-veg only" don't state one."""
    stated = "".join(
        clause for clause, asks in read_clauses(text.replace("-", " ")) if asks is None
    )
    match = DIET.search(stated) or HINGLISH_DIET.search(stated)
    if match is None and NO_MEAT.search(stated):
        return "veg"
    if (
        match is None
        or DENIED_BEFORE.search(stated[: match.start()])
        or DENIED_AFTER.match(stated[match.end() :])
    ):
        return None
    said = next(word for word in match.groups() if word)
    if said == "jain":
        return "jain"
    return "eggetarian" if said == "eggetarian" or EATS_EGG.search(text) else "veg"


def read_clauses(text: str) -> list[tuple[str, str | None]]:
    """Split text into clauses, each with the question it is part of, or None for a statement."""
    clauses: list[tuple[str, str | None]] = []
    for sentence in SENTENCE.findall(text):
        for part in CLAUSE.findall(sentence):
            if STARTS_A_QUESTION.match(part) or ENDS_WITH_KYA.search(part):
                clauses.append((part, part))
            elif "?" in part:
                # "I want a biryani, no nuts?" is one request, so its first half explains the rest.
                clauses.append((part, sentence))
            else:
                clauses.append((part, None))
    return clauses


LEADS_TO_AN_ANSWER = re.compile(
    r"^(?:(?:it|that)(?:'?s| is)|its|i mean|means|matlab|yeh|isko|a|an|the)\s+"
)


def find_unread_limits(message: str) -> list[str]:
    """List the Hindi words that name an allergen or a diet, but that we can't read."""
    return read_hindi_refusals(message).unread


def read_hindi_refusals(message: str) -> Refused:
    """Read what a message in Hindi script refuses. Nothing is refused in "क्या इसमें शहद है?"."""
    allergies: list[str] = []
    unread: list[str] = []
    if has_hindi(message):
        for sentence in SENTENCE.findall(to_latin(message).lower()):
            asks = STARTS_A_QUESTION.match(sentence) or ENDS_WITH_KYA.search(sentence)
            if (asks or "?" in sentence) and not (
                MY_ALLERGY.search(sentence)
                or (ASKS_FOR_FOOD.search(sentence) and not ABOUT_ONE_DISH.search(sentence))
            ):
                continue
            found = find_refused(sentence)
            allergies += found.allergies
            unread += found.unread
    return Refused(list(dict.fromkeys(allergies)), list(dict.fromkeys(unread)))


def read_english_word(answer: str) -> ChatLimits:
    """Read the answer to "what is it in English?", such as "peanuts" or "it's vegetarian"."""
    text = to_latin(answer).lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
    text = LEADS_TO_AN_ANSWER.sub("", text.strip())
    said = [UNTAGGED[text]] if text in UNTAGGED else leading_allergens(text, allergy=True)
    return find_limits(answer).tighten(diet=find_diet(f"i am {text}"), avoid=said)


def find_allergens(text: str) -> list[str]:
    text = re.sub(r"[-_/]", " ", NO_AS_AN_ANSWER.sub(" ", text))
    clauses = [clause for clause, asks in read_clauses(text) if leaves_something_out(clause, asks)]
    text = " ".join("".join(clauses).split())
    avoided = find_avoided(text)
    spoken = text
    for split, joined in HINGLISH_COMPOUNDS:
        spoken = split.sub(joined, spoken)
    in_hinglish = [
        thing
        for pattern in (*HINGLISH_AVOIDED, *HINGLISH_ALLERGIES)
        for words in pattern.findall(spoken)
        for thing in HINGLISH_AND.split(words)
    ]
    in_hinglish += [word for words in SPOKEN_LIST.findall(spoken) for word in end_of_list(words)]
    avoided += in_hinglish
    allergies = [
        thing
        for pattern in (*ALLERGIES, *HINGLISH_ALLERGIES)
        for words in pattern.findall(text)
        for thing in ALLERGY_LIST.split(words)
    ]
    found = [word for thing in avoided for word in leading_allergens(thing)]
    found += [word for thing in allergies for word in leading_allergens(thing, allergy=True)]
    found += [UNTAGGED[thing] for thing in in_hinglish if thing in UNTAGGED]
    return list(dict.fromkeys(found))


def end_of_list(words: str) -> list[str]:
    """Take "doodh dahi ghee" from "mujhe doodh dahi ghee", but nothing from "sirf anda"."""
    listed: list[str] = []
    for word in reversed(ENDS_IN_FILLERS.sub("", words).split()):
        if not lookup(word):
            return [] if word in {"sirf", "bas"} else listed
        listed.append(word)
    return listed


def named_allergens(messages: Iterable[str]) -> set[str]:
    """List every allergen the user named, whatever they said about it.

    This is only for telling them that a dish contains it. "Peanut chikki please" and "is there no
    peanut in it?" both name one, and neither may rule it out.
    """
    named: set[str] = set()
    for message in messages:
        # "Eggless" and "dairyfree" name one too.
        text = re.sub(r"(?:less|free)\b", " ", to_latin(message).lower())
        words = meaningful_words(text)
        named |= {word for word in words if ALLERGEN_WORDS & word_forms(word)}
    return {allergen for word in named for allergen in lookup(word)}


def allergens_to_point_out(dish_name: str, messages: Iterable[str]) -> set[str]:
    """List the allergens the user named, apart from asking for this very dish by its name.

    "Two egg fried rices please" already knows about the egg. Every other mention still counts, such
    as "is there egg in it?", or "egg fried rice gives me hives".
    """
    name = dish_name.split(" (")[0].lower()
    in_name = {allergen for word in meaningful_words(name) for allergen in lookup(word)}
    messages = list(messages)
    named = named_allergens(messages)
    if not named & in_name:
        return named
    asked_for = re.compile(rf"\b{re.escape(name)}s?\b")
    others = [message for message in messages if not is_plain_order(message, asked_for)]
    return (named - in_name) | named_allergens(others)


def is_plain_order(message: str, dish: re.Pattern[str]) -> bool:
    """Say whether a message asks for a dish and says nothing else at all."""
    text = " ".join(
        to_latin(message).lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'").split()
    )
    rest, times = dish.subn(" ", text)
    word = re.compile(r"[^\W_]+(?:'[^\W_]+)?")
    # An emoji can say it too, so only punctuation may be left over.
    says_more = word.sub("", rest).strip(" .,!?-") != ""
    known = all(found in ORDER_WORDS or found.isdecimal() for found in word.findall(rest))
    return times > 0 and known and not says_more


def leaves_something_out(clause: str, question: str | None) -> bool:
    """Tell a request like "a dosa with no nuts?" from a question like "no milk in it?"."""
    if NO_ALLERGY.search(clause):
        return False
    if question is None or MY_ALLERGY.search(clause):
        return True
    return ASKS_FOR_FOOD.search(question) is not None and not ABOUT_ONE_DISH.search(clause)


def leading_allergens(thing: str, *, allergy: bool = False) -> list[str]:
    """Take "dairy" from "dairy under 350", but nothing from "egg biryani" or "eggs are fine"."""
    found: list[str] = []
    for word in meaningful_words(thing):
        if lookup(word) and (allergy or ALLERGEN_WORDS & word_forms(word)):
            found.append(word)
        elif word in ENDS_THE_LIST:
            break
        else:
            return []
    return found


def numbers_in(message: str) -> set[int]:
    """List every number in a message, also counting "2k" as 2000 and "an hour" as 60."""
    text = to_latin(message).lower()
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
