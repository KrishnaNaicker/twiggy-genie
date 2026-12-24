"""Read the answer to "I couldn't read शहद. What is it in English?"."""

import re
from typing import Literal, NamedTuple

from app.domain.allergens import lookup, meaningful_words
from app.domain.chat_limits import UNTAGGED, ChatLimits, Diet
from app.domain.cities import ALIASES, CITIES
from app.domain.hindi import EVERYDAY, has_hindi, to_latin
from app.domain.language import ENGLISH, HINGLISH
from app.domain.refusals import ENGLISH_NAMES

DIET_WORDS: dict[str, Diet] = {
    **{"veg": "veg", "vegetarian": "veg", "shakahari": "veg", "pure veg": "veg"},
    **{"jain": "jain", "eggetarian": "eggetarian"},
}
LEAD = re.compile(
    r"^(?:(?:oh|yes|yeah|haan|ji|ok|okay|sorry|no|nahi)\s+)*"
    r"(?P<says_it>(?:(?:it|that|this)(?:'?s| is| means)?|means?|matlab|yeh|woh|isko|i mean)\s+)*"
    r"(?:(?:called|just|only|a|an|the|my|our|some|like)\s+)*"
)
TAIL = re.compile(
    r"(?:\s+(?:in english|please|ji|hai|hota hai|kehte hain|bolte hain|only|allergy|allergies))+$"
)
# Only clear words count. "Never mind" doesn't say that it isn't an allergy.
NOT_A_FOOD = re.compile(
    r"\b(?:not|isn'?t|is not|no) (?:a |an |any |my |really )*(?:food|allerg\w+|ingredient|edible)\b"
    r"|\bnothing to do with food\b|\ballergy nahi\b|\b(?:cheez|cheese) nahi hai\b"
)
STILL_WORRIED = re.compile(r"\b(?:but|lekin|par|magar|though|can'?t|cannot|avoid|se allergy hai)\b")
NOT_FOOD_NOUNS = {
    *("city", "town", "village", "place", "area", "state", "country", "street", "road", "shehar"),
    *(
        "dilli",
        "jagah",
        "name",
        "naam",
        "surname",
        "person",
        "friend",
        "dost",
        "brother",
        "sister",
        "bhai",
    ),
    *(
        "bhai",
        "behen",
        "neighbour",
        "neighbor",
        "boss",
        "teacher",
        "office",
        "school",
        "college",
        "shop",
    ),
    *("job", "work", "word", "festival", "day", "time", "language", "spoon", "fork", "cutlery"),
    *("napkin", "tissue", "typo", "mistake", "galti", "colour", "color", "number", "student"),
}
# With one of these the user is ordering, not explaining.
DISHES = {
    *("dosa", "idli", "sambar", "vada", "upma", "biryani", "paratha", "pav", "bhaji", "puri"),
    *("chaat", "noodles", "roll", "salad", "khichdi", "chikki", "curry", "thali", "pizza"),
    *("burger", "sandwich", "momo", "momos", "samosa", "pasta", "soup", "chai", "tea", "coffee"),
    *("lassi", "juice", "naan", "roti", "rice", "tikka", "korma", "kofta", "manchurian", "fry"),
    *("masala", "makhani", "bhature", "dal", "bowl", "brownie", "custard", "dabeli", "bhel"),
}
SAYS_NOTHING = {
    *("never", "mind", "forget", "ignore", "skip", "later", "maybe", "know", "idk", "hmm", "umm"),
    *("haha", "lol", "hello", "hi", "hey", "thanks", "thank", "sorry", "nothing", "none", "sure"),
    *("yes", "yeah", "ok", "okay", "whatever", "same", "food", "dish", "spicy", "sweet", "mild"),
    *("cheap", "fast", "quick", "light", "one", "two", "three", "mean", "say", "said", "rather"),
    *("think", "tell", "let", "go", "ahead", "do", "done", "cancel", "stop", "wait", "help", "why"),
    *("also", "really", "very", "good", "bad", "nice", "see", "look", "looking", "try", "again"),
    *("eat", "eating", "ate", "am", "be", "been", "has", "had", "allergic", "avoid", "today"),
}
LONGEST_NAME = 3


class WordAnswer(NamedTuple):
    # Unclear means that the word stays open.
    kind: Literal["named", "not_food", "unclear"]
    limits: ChatLimits = ChatLimits()


UNCLEAR = WordAnswer("unclear")


def read_word_answer(message: str) -> WordAnswer:
    text = to_latin(message).lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
    if NOT_A_FOOD.search(text) and not STILL_WORRIED.search(text):
        return WordAnswer("not_food")
    # "It's honey, and no dairy please" answers first. The rest is read like any message.
    parts = [part.strip() for part in re.split(r"[,.;!?\n]+", text) if part.strip()]
    answers = [part for part in parts if part not in {"no", "nahi", "yes", "haan", "ok", "oh"}]
    if not answers:
        return UNCLEAR
    limits = ChatLimits()
    for position, said in enumerate(re.split(r"\s+(?:and|aur|or|ya)\s+", answers[0])):
        found = read_name(said)
        if position == 0 and found.kind != "named":
            return found
        limits = limits.merge(found.limits)
    return WordAnswer("named", limits)


def read_name(said: str) -> WordAnswer:
    lead = LEAD.match(said)
    name = TAIL.sub("", said[lead.end() :] if lead else said).strip()
    words = re.findall(r"[a-z]+(?:'[a-z]+)?", name)
    if not words or has_hindi(name):
        return UNCLEAR
    if words[-1] in NOT_FOOD_NOUNS or name in CITIES or name in ALIASES:
        return WordAnswer("not_food")
    if name in DIET_WORDS:
        return WordAnswer("named", ChatLimits(diet=DIET_WORDS[name]))
    ordinary = ENGLISH | HINGLISH | SAYS_NOTHING | EVERYDAY.keys()
    if len(words) > LONGEST_NAME or any(word in ordinary for word in words):
        return UNCLEAR
    explains = lead is not None and lead["says_it"] is not None
    if not explains and any(word in DISHES for word in words):
        return UNCLEAR
    if name in UNTAGGED:
        name = UNTAGGED[name]
    elif not all(lookup(word) for word in meaningful_words(name)):
        name = " ".join(ENGLISH_NAMES.get(word, word) for word in words)
    return WordAnswer("named", ChatLimits().tighten(avoid=[name]))
