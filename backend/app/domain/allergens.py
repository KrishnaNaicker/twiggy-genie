import re
from collections.abc import Iterable
from typing import NamedTuple

SYNONYMS: dict[str, frozenset[str]] = {
    word: frozenset(allergens)
    for allergens, words in {
        ("dairy",): "dairy milk lactose paneer cheese butter ghee curd yogurt yoghurt cream whey"
        " casein buttermilk dahi doodh malai khoya",
        ("gluten",): "gluten wheat maida atta semolina suji sooji rava barley",
        ("soy",): "soy soya soja soybean soyabean soyabin tofu",
        ("egg",): "egg anda ande anday",
        ("peanut",): "peanut groundnut moongphali singdana",
        (
            "tree_nut",
        ): "treenut dryfruit cashew cashewnut kaju almond badam pista pistachio walnut akhrot"
        " hazelnut pecan macadamia",
        ("shellfish",): "shellfish crustacean prawn shrimp crab lobster jhinga seafood mollusc"
        " mollusk oyster mussel squid clam scallop calamari octopus crayfish",
        ("peanut", "tree_nut"): "nut",
    }.items()
    for word in words.split()
}
# Seafood also covers fish, which the dataset doesn't tag, so the guardrails need the word itself.
ALSO_CUSTOM = {"seafood"}
NOT_ALLERGENS = {"none", "no", "nil", "na", "n a"}

WORD = re.compile(r"[^\W_]+")
GAP = r"(?:\s+|[-_])"
COMPOUNDS = (
    (re.compile(rf"\btree{GAP}?nut"), "treenut"),
    (re.compile(rf"\bshell{GAP}?fish"), "shellfish"),
    (re.compile(rf"\bsea{GAP}?food"), "seafood"),
    (re.compile(rf"\bdry{GAP}?fruit"), "dryfruit"),
    (re.compile(rf"\bm(?:oo|u)ng{GAP}?(?:ph|f)ali"), "moongphali"),
)
TREE_NUTS = "|".join(word for word, found in SYNONYMS.items() if found == {"tree_nut"})
PLANTS = "|".join(
    [word for word, found in SYNONYMS.items() if found <= {"soy", "peanut", "tree_nut"}]
    + ["coconut", "oat", "rice"]
)
# The second word of "cashew nuts" or "almond milk" would otherwise add peanut or dairy.
MISLEADING_PAIRS = (
    re.compile(rf"\b({TREE_NUTS}){GAP}nuts?\b"),
    re.compile(rf"\b({PLANTS}){GAP}(?:milk|butter|cheese|cream|curd|yogh?urt)\b"),
)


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
        words = meaningful_words(entry)
        if " ".join(words) in NOT_ALLERGENS:
            continue
        matches = [lookup(word) for word in words]
        known.update(*matches)
        if not all(matches) or ALSO_CUSTOM.intersection(words):
            custom.add(" ".join(entry.lower().split()))
    return AllergenList(sorted(known), sorted(custom))


def meaningful_words(text: str) -> list[str]:
    """Split text into lowercase words, reading phrases like "shell fish" as one word."""
    text = text.lower()
    for phrase, word in COMPOUNDS:
        text = phrase.sub(word, text)
    for pair in MISLEADING_PAIRS:
        text = pair.sub(r"\1", text)
    return WORD.findall(text)


def lookup(word: str) -> frozenset[str]:
    return frozenset().union(*(SYNONYMS.get(form, frozenset()) for form in word_forms(word)))


def word_forms(word: str) -> set[str]:
    """Return the word and every singular it could be the plural of."""
    forms = {word}
    if word.endswith("s"):
        forms.add(word[:-1])
    if word.endswith("es"):
        forms.add(word[:-2])
    if word.endswith("ies"):
        forms.add(word[:-3] + "y")
    return forms
