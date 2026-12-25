"""Read the answer to "I couldn't read शहद. What is it in English?".

People also answer with something else, such as "send it to my office" or "it's urgent". So a word
only closes on a food we know the name of, or on a direct "it's a city". Anything else leaves it
open, and it stays on the ticket as "Not confirmed".
"""

import re
from typing import Literal, NamedTuple

from app.domain.allergens import lookup, meaningful_words, word_forms
from app.domain.chat_limits import UNTAGGED, ChatLimits, Diet
from app.domain.cities import ALIASES, CITIES
from app.domain.hindi import EVERYDAY, to_latin
from app.domain.language import ENGLISH, HINGLISH
from app.domain.refusals import ENGLISH_NAMES

DIET_WORDS: dict[str, Diet] = {
    **{"veg": "veg", "vegetarian": "veg", "shakahari": "veg", "pure veg": "veg"},
    **{"jain": "jain", "eggetarian": "eggetarian"},
}
LEAD = re.compile(
    r"^(?:(?:oh|yes|yeah|haan|ji|ok|okay|sorry)\s+)*"
    r"(?P<says_it>(?:(?:it|that|this)(?:'?s| is| means)|means?|matlab|yeh|woh|isko|i mean)\s+"
    r"|(?:he|she|i|we|they)(?:'s|'m|'re| is| am| are)? allergic to\s+)*"
    r"(?:(?:called|just|only|a|an|the|my|our|some|like|raw|fresh|pure|plain|real)\s+)*"
)
# "Honey for my brother" names it in its first words.
MORE = re.compile(r"\s+(?:for|because|se allergy)\b.*")
TAIL = re.compile(
    r"(?:\s+(?:in english|please|ji|hai|hota hai|kehte hain|bolte hain|only|allergy|allergies))+$"
)
# Only a direct explanation counts. "Never mind" doesn't say that it isn't an allergy.
NOT_A_FOOD = re.compile(
    r"\b(?:not|isn'?t|is not) (?:a |an |any |my |really )*(?:food|allerg\w+|ingredient|edible)\b"
    r"|\bno allerg\w+\b|\bnothing to do with food\b|\ballergy nahi\b"
    r"|\b(?:cheez|cheese) nahi hai\b"
)
STILL_WORRIED = re.compile(r"\b(?:but|lekin|par|magar|though|can'?t|cannot|avoid|se allergy hai)\b")
NOT_FOOD_NOUNS = {
    *("city", "town", "village", "place", "area", "state", "country", "street", "road", "shehar"),
    *("dilli", "jagah", "name", "naam", "surname", "person", "friend", "dost", "brother"),
    *("sister", "bhai", "behen", "neighbour", "neighbor", "boss", "teacher", "office", "school"),
    *("college", "shop", "job", "work", "word", "festival", "language", "spoon", "fork"),
    *("cutlery", "napkin", "tissue", "typo", "mistake", "galti", "colour", "color", "number"),
}
# What people are allergic to or don't eat, besides the allergens that menus tag. Dishes aren't in
# here: "masala dosa" answers with an order.
INGREDIENTS = {
    *("honey", "jackfruit", "water chestnut", "chestnut", "kiwi", "kiwi fruit", "banana", "mango"),
    *("apple", "orange", "lemon", "lime", "grape", "grapes", "pineapple", "papaya", "guava"),
    *("strawberry", "blueberry", "raspberry", "cherry", "peach", "pear", "plum", "apricot", "fig"),
    *("date", "dates", "raisin", "pomegranate", "watermelon", "melon", "lychee", "litchi", "berry"),
    *("avocado", "tomato", "potato", "aloo", "onion", "garlic", "ginger", "carrot", "beetroot"),
    *("radish", "turnip", "cabbage", "cauliflower", "broccoli", "spinach", "lettuce", "celery"),
    *("cucumber", "pumpkin", "gourd", "bitter gourd", "bottle gourd", "zucchini", "eggplant"),
    *("aubergine", "brinjal", "okra", "ladyfinger", "capsicum", "bell pepper", "mushroom", "peas"),
    *("corn", "maize", "sweetcorn", "bean", "beans", "green beans", "kidney beans", "chickpea"),
    *("chickpeas", "lentil", "lentils", "dal", "gram flour", "besan", "yam", "sweet potato"),
    *("rice", "oats", "oat", "rye", "millet", "ragi", "bajra", "jowar", "buckwheat", "quinoa"),
    *("grain", "grains", "corn flour", "rice flour", "flour", "yeast", "starch", "sabudana"),
    *("tapioca", "sago", "sugar", "jaggery", "salt", "vinegar", "oil", "mustard oil", "olive oil"),
    *("coconut oil", "sunflower oil", "palm oil", "olive", "olives", "chilli", "chili", "pepper"),
    *("black pepper", "turmeric", "cumin", "coriander", "cinnamon", "cardamom", "clove", "cloves"),
    *("saffron", "fennel", "fenugreek", "asafoetida", "hing", "nutmeg", "bay leaf", "mint"),
    *("basil", "curry leaves", "tamarind", "kokum", "poppy seeds", "sunflower seeds", "flax"),
    *("flaxseed", "chia", "pumpkin seeds", "melon seeds", "sesame seeds", "lupin", "pine nut"),
    *("chocolate", "cocoa", "coffee", "tea", "alcohol", "wine", "beer", "gelatin", "gelatine"),
    *("msg", "ajinomoto", "food colour", "food color", "preservatives", "vanilla", "chicken"),
    *("mutton", "lamb", "beef", "pork", "ham", "bacon", "meat", "duck", "turkey", "tuna"),
    *("salmon", "anchovy", "sardine", "mackerel", "pomfret", "rohu", "bhetki", "hilsa"),
    *("bamboo", "bamboo shoot", "lotus stem", "lotus root", "drumstick", "moringa", "rose"),
}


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
    small = {"no", "nahi", "yes", "haan", "ok", "oh", "sorry", "oh sorry"}
    answers = [part for part in parts if part not in small]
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
    rest = MORE.sub("", said[lead.end() :] if lead else said)
    name = " ".join(ENGLISH_NAMES.get(word, word) for word in TAIL.sub("", rest).split())
    if name in DIET_WORDS:
        return WordAnswer("named", ChatLimits(diet=DIET_WORDS[name]))
    if food := find_food(name):
        return WordAnswer("named", ChatLimits().tighten(avoid=[food]))
    # "शहर है" is as direct as "it's a city". "Delhi" may be where the order should go.
    is_direct = (lead and lead["says_it"]) or re.search(r"\bhai$", said)
    if is_direct and is_no_food(name):
        return WordAnswer("not_food")
    return UNCLEAR


def find_food(name: str) -> str | None:
    if name in UNTAGGED:
        return UNTAGGED[name]
    words = meaningful_words(name)
    if words and all(lookup(word) for word in words):
        return name
    return name if word_forms(name) & INGREDIENTS else None


def is_no_food(name: str) -> bool:
    if name in CITIES or name in ALIASES:
        return True
    *before, last = name.split() or [""]
    ordinary = ENGLISH | HINGLISH | EVERYDAY.keys()
    return last in NOT_FOOD_NOUNS and len(before) < 2 and ordinary.isdisjoint(before)
