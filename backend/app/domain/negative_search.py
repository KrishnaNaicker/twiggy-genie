"""Spot searches for the absence of something, which name matching would get backwards.

"no peanuts" resembles Peanut Chikki, so these searches are answered with the right filter instead.
"""

import json
import re

NOT = r"(?:no|non|not|nothing|never|without|avoid(?:ing)?|exclud(?:e|ing)|except|skip|minus|don'?t)"
PADDING = r"(?:(?:too|very|so|that|much|really|extra|want|like|it|be|any|anything|with)\s+)*"

MILDER = re.compile(rf"\b(?:{NOT}|less)\s+{PADDING}(?:spic\w*|hot)\b|\bmild\b")
VEGAN = re.compile(r"\b(?:vegan|plant based)\b")
NO_MEAT = re.compile(rf"\b{NOT}\s+{PADDING}(?:meat|non ?veg)|\bmeat ?(?:less|free)\b")
NON_VEG = re.compile(r"\bnon ?veg")
AVOIDED = (
    re.compile(r"\b(egg) ?less\b"),
    re.compile(r"\bfree (?:from|of) (.+)"),
    re.compile(r"\b(\w+?) ?free\b"),
    re.compile(r"\ballergic to (.+)"),
    re.compile(r"\b(\w+) allerg(?:y|ies)\b"),
    re.compile(rf"\b{NOT}\b(.+?)(?=\b{NOT}\b|$)"),
)
LIST_BREAK = re.compile(r"[,;&+]|\b(?:and|or|but)\b")
SMALL_WORDS = re.compile(
    rf"\b(?:{NOT}|a|any|the|with|to|eat|want|have|in|it|please|food|dish(?:es)?)\b"
)


def explain_negative(query: str) -> str | None:
    """Say which filter to use for a query like "no peanuts", or None for an ordinary query."""
    text = re.sub(r"[-_/\s]+", " ", query.lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'"))
    if MILDER.search(text):
        return "For milder food, leave query out and use max_spice (0 is not spicy, 2 is mild)."
    if VEGAN.search(text):
        return (
            'The menus have no vegan label. The closest is veg: true with avoid: ["dairy"].'
            " Tell the user that this can't be guaranteed vegan."
        )
    if NO_MEAT.search(text):
        return "For food without meat, fish or egg, leave that out of query and use veg: true."
    if NON_VEG.search(text):
        return (
            "There is no non-veg filter. Search for the dish itself, such as chicken. The profile's"
            " diet already decides whether non-veg dishes are allowed."
        )
    things = find_avoided(text)
    if not things:
        return None
    return (
        "query is only for what to look for. Put what to leave out in avoid instead, for example"
        f" avoid: {json.dumps(things, ensure_ascii=False)}."
    )


def find_avoided(text: str) -> list[str]:
    phrases = [phrase for pattern in AVOIDED for phrase in pattern.findall(text)]
    things = [
        " ".join(SMALL_WORDS.sub(" ", part).split())
        for phrase in phrases
        for part in LIST_BREAK.split(phrase)
    ]
    return list(dict.fromkeys(thing for thing in things if thing))
