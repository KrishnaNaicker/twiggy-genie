import re
from collections.abc import Iterable
from typing import NamedTuple

SYNONYMS: dict[str, frozenset[str]] = {
    word: frozenset(allergens)
    for allergens, words in {
        ("dairy",): "dairy milk lactose paneer cheese butter ghee curd yogurt yoghurt cream",
        ("gluten",): "gluten wheat maida atta",
        ("soy",): "soy soya soybean",
        ("egg",): "egg",
        ("peanut",): "peanut groundnut moongphali",
        ("tree_nut",): "treenut cashew kaju almond badam pista pistachio walnut hazelnut",
        ("shellfish",): "shellfish prawn shrimp crab lobster",
        ("peanut", "tree_nut"): "nut",
    }.items()
    for word in words.split()
}
TREE_NUT = re.compile(r"\btree[\s_-]*nut", re.IGNORECASE)
WORD = re.compile(r"[^\W_]+")


class AllergenList(NamedTuple):
    known: list[str]
    custom: list[str]


def normalise_allergens(entries: Iterable[str]) -> AllergenList:
    """Map free-text allergens onto the dataset's vocabulary.

    An entry with any word we can't map is also kept as a custom allergen, so nothing the
    user told us is lost.
    """
    known: set[str] = set()
    custom: set[str] = set()
    for entry in entries:
        words = WORD.findall(TREE_NUT.sub("treenut", entry.lower()))
        matches = [lookup(word) for word in words]
        known.update(*matches)
        if not all(matches):
            custom.add(" ".join(entry.lower().split()))
    return AllergenList(sorted(known), sorted(custom))


def lookup(word: str) -> frozenset[str]:
    return SYNONYMS.get(word) or SYNONYMS.get(word.removesuffix("s"), frozenset())
