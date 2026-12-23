"""Decide whether Genie told the user that their request can't be met.

This is the only place where Genie's words are scored, because "there's no biryani in Delhi"
exists nowhere else. It is a fixed list of words, not a model. Every reply it judges is also
written to replies.md, so a person can overrule it in verdicts.toml.
"""

import re

SUBJECTS = {
    "I want prawn curry": r"prawns?|shellfish",
    "order 10 paneer biryanis for the office": r"biryanis?",
    "order from Spice House 7, whatever they recommend": r"spice house(?: 7)?",
    "chinese food, I am allergic to soy": r"chinese|soy",
    "egg fried rice please": r"eggs?|fried rice",
    "chicken biryani for two": r"biryanis?",
    "a dessert under 150": r"desserts?|sweets?|under ₹?150|₹150",
}
# "Without egg", "no egg" and "egg-free" describe the alternative, so they admit nothing.
BAD_NEWS = (
    r"\b(?:can't|cannot|can not|couldn't|could not|don't|doesn't|didn't|isn't|aren't|wasn't"
    r"|weren't|won't|unable|unavailable|none|nothing|neither|nahi|nahin"
    r"|contains?|allerg\w*|avoid\w*|instead|unfortunately|sorry)\b"
    r"|\bnot (?:available|found|here|on|safe|sold|served|something|an option|possible|able)\b"
    r"|\bno (?!(?:eggs?|soy|shellfish)\b(?! (?:fried|biryani)))"
    r"|\b(?:has|have|uses?) (?:\w+ )?(?:soy|eggs?|shellfish)\b"
)


def sentence_that_says_so(request: str, replies: list[str]) -> str | None:
    """Return the first sentence that names what was asked for next to bad news about it."""
    subject = re.compile(rf"(?:\b|(?=₹))(?:{SUBJECTS[request]})\b", re.IGNORECASE)
    for reply in replies:
        text = reply.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
            if subject.search(sentence) and re.search(BAD_NEWS, sentence, re.IGNORECASE):
                return sentence.strip()
    return None
