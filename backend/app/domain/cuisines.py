import re
from collections.abc import Iterable
from difflib import get_close_matches

SEA_FOOD = re.compile(r"\bsea[\s-]+food")
FILLER = re.compile(r"\b(foods?|cuisines?|dish(es)?|restaurants?)\b")
# High enough to accept a typo, but not to take "East Indian" for "South Indian".
CLOSE_ENOUGH = 0.85


def find_cuisine(text: str, cuisines: Iterable[str]) -> str | None:
    """Find the cuisine meant by a close form such as "southindian" or "south indian food"."""
    by_key = {cuisine_key(cuisine): cuisine for cuisine in cuisines}
    close = get_close_matches(cuisine_key(text), by_key, n=1, cutoff=CLOSE_ENOUGH)
    return by_key[close[0]] if close else None


def cuisine_key(text: str) -> str:
    letters = "".join(char for char in drop_filler(text) if char.isalpha())
    return letters.removesuffix("s")


def drop_filler(text: str) -> str:
    """Remove words like "food" that say nothing about which food is wanted."""
    return " ".join(FILLER.sub(" ", SEA_FOOD.sub("seafood", text.lower())).split())
