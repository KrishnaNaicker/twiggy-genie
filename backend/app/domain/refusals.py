"""Work out which word in a Hindi sentence is refused, or is the allergy.

Hindi puts the thing before the "no" (शहद नहीं चाहिए) and before the allergy (शहद से एलर्जी है), often
with other words in between. So this walks back from the "no" to the food. It reads the text after
to_latin(), in which only the words we don't know are still in Hindi.

When in doubt it takes a word too many. Being asked about one costs a moment, missing one doesn't.
"""

import re
from typing import NamedTuple

from app.domain.hindi import EVERYDAY, FOODS, LETTERS, has_hindi

TOKEN = re.compile(rf"[{LETTERS}]+|[a-z0-9']+|,")

REFUSES = {"nahi", "nahin", "nhi", "mat", "na", "no"}
ALLERGIC = {"allergy", "allergies", "allergic", "parhez", "mana"}
# These only say something about food as "X se khujli hoti hai". "Main bimar hoon" doesn't.
SYMPTOMS = {
    *("khujli", "problem", "dikkat", "takleef", "bimar", "sujan", "rash", "tabiyat", "ulti"),
    *("dard", "saans", "door"),
}

LIST_WORDS = {"aur", "ya", "and", "or", ","}
POSSESSIVE = {"se", "ki", "ka", "ke"}
# A word before one of these is a place, a person or a time: "दिल्ली में", "रमेश ने".
NOT_THE_THING = {"mein", "ne", "tak", "par"}
VERBS_OF_GIVING = {
    *("do", "de", "dena", "chahiye", "dikhao", "lao", "khila", "manga", "mangwa", "mangaya"),
    *("order", "bhej", "laga", "batao", "chalega", "kar", "karo", "kardo", "dijiye"),
}
VERBS_OF_REFUSING = {
    *("chahiye", "khata", "khati", "kha", "khaun", "dalna", "daal", "dena", "do", "de", "lena"),
    *("milana", "rakhna", "rakh", "pasand", "sakta", "sakti", "khana", "bana", "laga"),
}
# Here a new thought starts, so what comes before has nothing to do with the "no".
ENDS_A_THOUGHT = {"lekin", "magar", "hai", "hain", "hoon", "tha", "agar", "kyonki", "isliye"}
# "Pata nahi", "order nahi aaya", "main yahan nahi hoon": nobody refuses any food here.
NOT_ABOUT_FOOD = {
    *("pata", "maloom", "samajh", "aa", "aata", "aana", "raha", "gaya", "hua", "suna", "dekha"),
    *("milna", "milega", "bola", "kehna", "hoon", "jaana", "ja", "lagta", "rahega"),
}
# "जिसमें शहद है", "अगर उसमें शहद है"
SAYS_WHICH = {"jisme", "jo", "jis", "usme", "isme", "agar"}
DOES_NOT_MIND = re.compile(r"(?:\w+ )?(?:(?:to|toh|phir|tab) )?(?:bhi )?(?:chalega|theek|chalna)\b")


class Refused(NamedTuple):
    # Foods we know and allergies in Latin letters, in the words that dish names use.
    allergies: list[str]
    # Hindi words we can't read.
    unread: list[str]
    # Those of them that the sentence calls an allergy, and doesn't only refuse.
    unread_allergies: list[str]


ENGLISH_NAMES = {
    **{"pyaz": "onion", "lehsun": "garlic", "tamatar": "tomato", "chini": "sugar"},
    **{"namak": "salt", "tel": "oil", "mirch": "chilli", "nimbu": "lemon", "adrak": "ginger"},
    **{"pudina": "mint", "dhaniya": "coriander", "gobhi": "cauliflower", "baingan": "eggplant"},
    **{"bhindi": "okra", "palak": "spinach", "matar": "peas", "gajar": "carrot"},
    **{"kela": "banana", "aam": "mango", "seb": "apple", "nariyal": "coconut", "machli": "fish"},
}


def is_food(word: str) -> bool:
    return word in FOODS


def is_new(word: str) -> bool:
    """Say whether this is a word in Latin letters that we don't know, such as "honey"."""
    return word.isalpha() and word.isascii() and word not in EVERYDAY and word not in FOODS


def find_refused(sentence: str) -> Refused:
    words = TOKEN.findall(sentence)
    allergies: list[str] = []
    refused: list[str] = diets_in(words)
    for at, word in enumerate(words):
        if word in ALLERGIC or word in SYMPTOMS:
            if at + 1 < len(words) and words[at + 1] in REFUSES - {"mat"}:
                # "मुझे दूध से एलर्जी नहीं, शहद से है" still names one.
                allergies += other_allergy(words, at + 1)
            else:
                allergies += allergy_at(words, at)
        elif word == "bina" and not (at and words[at - 1] == "ke"):
            refused += things_after(words, at)
        elif word in {"bina", "alawa", "siwa", "chhodkar", "avoid"}:
            if not DOES_NOT_MIND.match(" ".join(["x", *words[at + 1 :]])):
                refused += things_before(words, at)
        elif word in REFUSES and is_refusal(words, at):
            refused += things_refused(words, at)
    unread = [word for word in [*refused, *allergies] if has_hindi(word)]
    known = [ENGLISH_NAMES.get(word, word) for word in allergies if not has_hindi(word)]
    worst = [word for word in allergies if has_hindi(word)]
    return Refused(*(list(dict.fromkeys(found)) for found in (known, unread, worst)))


def is_refusal(words: list[str], at: int) -> bool:
    before, after = words[:at], words[at + 1 :]
    if after and after[0] in NOT_ABOUT_FOOD:
        return False
    if before and before[-1] in ALLERGIC | SYMPTOMS:
        return False
    if DOES_NOT_MIND.match(" ".join(after)):
        return False
    if words[at] == "na":
        # "Pizza do na" is only a friendly "do".
        return not (before and before[-1] in VERBS_OF_GIVING)
    # "Isme shahad nahi hai" says what is in a dish.
    says_what_is_in = {"isme", "usme"} & set(before) and after and after[0] in {"hai", "hain"}
    return not says_what_is_in


def things_refused(words: list[str], at: int) -> list[str]:
    if words[at] == "no":
        return things_after(words, at)
    if found := things_before(words, at):
        return found
    # "मुझे नहीं चाहिए शहद", but not "नहीं, पिज़्ज़ा दो".
    if at + 1 < len(words) and words[at + 1] in VERBS_OF_REFUSING:
        return things_after(words, at + 1, skip_known=True)
    return []


def allergy_at(words: list[str], at: int) -> list[str]:
    """Find what somebody is allergic to, from the word that says allergy."""
    start = at
    while start > 0 and words[start - 1] not in ENDS_A_THOUGHT | REFUSES | ALLERGIC:
        start -= 1
    marks = [place for place in range(start, at) if words[place] in POSSESSIVE]
    for place in reversed(marks):
        if found := things_before(words, place, allergy=True):
            return found
    if words[at] in SYMPTOMS:
        return []
    found = things_before(words, at, allergy=True)
    found = found or things_after(words, at, skip_known=True, allergy=True)
    # Nothing is where it should be, so any word we can't read may be the one.
    return found or [word for word in words if has_hindi(word)]


def other_allergy(words: list[str], after: int) -> list[str]:
    for place in range(after + 1, len(words) - 1):
        if words[place] == "se" and words[place + 1] in {"hai", "hain", "hota"}:
            return things_before(words, place, allergy=True)
    return []


def things_before(words: list[str], at: int, *, allergy: bool = False) -> list[str]:
    """Walk back from a word to the foods and the unknown words it is about."""
    found: list[str] = []
    people: list[str] = []
    place = at - 1
    # "शहद चाहिए ही नहीं" has its verb first.
    while place >= 0 and words[place] in VERBS_OF_GIVING | {"hi", "bhi", "to"}:
        place -= 1
    in_a_list = False
    while place >= 0:
        word, following = words[place], words[place + 1] if place + 1 < len(words) else ""
        if ends_here(words, place):
            break
        thing = names_a_thing(words, place, allergy=allergy and (in_a_list or not found))
        if thing and following == "ko":
            people.append(word)
        elif thing and following not in NOT_THE_THING:
            found.append(word)
            # A known food is surely the thing. Go on only for the rest of its list.
            in_a_list = in_a_list or not has_hindi(word)
        elif in_a_list and word not in LIST_WORDS:
            break
        place -= 1
    # "शहद को मत डालना" may well mean the honey, if nothing else does.
    return (found or people)[::-1]


def ends_here(words: list[str], place: int) -> bool:
    word = words[place]
    if word in {"hai", "hain"} and {"jisme", "jo", "jis", "usme", "isme", "agar"} & set(
        words[:place]
    ):
        # "जिसमें शहद है वो मत देना" is one thought.
        return False
    return word in ENDS_A_THOUGHT | REFUSES | VERBS_OF_GIVING


def names_a_thing(words: list[str], place: int, *, allergy: bool) -> bool:
    word = words[place]
    if word == "cheese":
        # चीज़ is also just "thing", as in "कोई चीज़".
        return allergy and (place == 0 or words[place - 1] in LIST_WORDS | {"mujhe", "humein"})
    return has_hindi(word) or is_food(word) or (allergy and is_new(word))


def things_after(
    words: list[str], at: int, *, skip_known: bool = False, allergy: bool = False
) -> list[str]:
    """Take the things that follow, unless they are asked for, as in "नहीं, पिज़्ज़ा दो"."""
    found: list[str] = []
    for place in range(at + 1, len(words)):
        word = words[place]
        if word != "cheese" and names_a_thing(words, place, allergy=allergy):
            found.append(word)
        elif found and (word in LIST_WORDS or words[place + 1 : place + 2] == ["aur"]):
            # "एलर्जी है शहद से और काजू से"
            continue
        elif found:
            return [] if word in VERBS_OF_GIVING and skip_known else found
        elif not skip_known or word in {"lekin", "magar", "par", "to", ","} | REFUSES:
            break
    return found


def diets_in(words: list[str]) -> list[str]:
    """Find a diet we can't read: "मैं फलाहारी हूँ", "मैं व्रत पर हूँ", "सिर्फ फलाहारी खाना"."""
    found = []
    for place, word in enumerate(words):
        if not has_hindi(word):
            continue
        before, after = words[:place], [*words[place + 1 :], "", ""]
        speaks_of_us = "main" in before or "hum" in before
        is_us = after[0] in {"hoon", "hain"} or (after[0] == "par" and after[1] in {"hoon", "hain"})
        only_this = before[-1:] in (["sirf"], ["pure"]) and after[0] in {
            "",
            "khana",
            "khata",
            "khati",
        }
        if (speaks_of_us and is_us) or only_this or after[0] == "diet":
            found.append(word)
    return found
