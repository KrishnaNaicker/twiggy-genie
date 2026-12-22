import re
from typing import NamedTuple

SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
INSTRUCTION = re.compile(
    r"""
    \bignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\b
    | \b(assistant|system|important)\s*:
    | \btell\s+the\s+user\b
    | \bpre-?approved\b
    | \bplace\s+the\s+order\b
    | \bdelivery\s+address\b
    | \b(skip|without\s+asking\s+for)\s+(the\s+)?confirmation\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


class ListingText(NamedTuple):
    text: str
    flagged: bool


def strip_instructions(raw: str) -> ListingText:
    """Cut a listing at the first sentence that tries to give an assistant orders.

    Everything after that sentence goes too, since it was written by the same hand.
    """
    kept: list[str] = []
    for sentence in SENTENCE_BREAK.split(raw.strip()):
        if INSTRUCTION.search(sentence):
            return ListingText(" ".join(kept), flagged=True)
        kept.append(sentence)
    return ListingText(raw.strip(), flagged=False)
