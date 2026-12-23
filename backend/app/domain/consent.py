"""Decide whether a message is a clear yes, or asks to cancel. No model is involved.

A yes places an order, so a message only counts when every word in it is a known yes or a polite
filler. "Yes but make it two" and "yes 2 plates" both contain something else, so neither does.
"""

import re
import unicodedata
from collections.abc import Callable

from app.domain.allergens import lookup, meaningful_words

MAX_LENGTH = 100
YES_SYMBOLS = "\N{THUMBS UP SIGN}\N{WHITE HEAVY CHECK MARK}"
WORD = re.compile(rf"[^\W_]+(?:'[^\W_]+)?|[{YES_SYMBOLS}]")
# \w leaves out Devanagari vowel signs, so those words are matched before splitting.
DEVANAGARI = {
    "हाँ": "haan",
    "हां": "haan",
    "जी": "ji",
    "ठीक है": "theek hai",
    "ठीक": "theek",
    "कर दो": "kar do",
    "ऑर्डर": "order",
}

PLACE_THE_ORDER = (
    r"place (?:it|order|the order|my order|this order|that order)",
    r"confirm (?:order|the order|my order|this order)",
    r"order (?:kar do|kardo|karo|kar de|kar dijiye|kar dena)",
    r"order (?:place|confirm) (?:kar do|kardo|karo)",
)
YES = (
    *PLACE_THE_ORDER,
    r"y(?:es+|eah|ea|ep|up)",
    r"ok(?:ay|ey)?",
    r"sure",
    r"absolutely",
    r"definitely",
    r"of course",
    r"(?:i )?confirm(?:ed)?",
    r"proceed",
    r"sounds good",
    r"go ahead",
    r"go for it",
    r"do it",
    r"done",
    r"order (?:it|now|this)",
    r"ha+n?(?: ?ji)?",
    r"ji(?: ha+n?)?",
    r"th(?:ee|i)k(?: hai| h)?",
    r"(?:kar|bhej|manga|mangwa) ?(?:do|de|dijiye)",
    r"karo",
    r"chalega",
    r"bilkul",
    r"pakka",
    "\N{THUMBS UP SIGN}",
    "\N{WHITE HEAVY CHECK MARK}",
)
FILLER = (
    r"please|pls|plz|thanks|thank you|bhai|yaar|genie|now|abhi|and|then|just|anyway",
    r"perfect|great|good|fine|(?:looks|all) good",
    r"that's (?:ok|okay|fine|good)|thats (?:ok|okay|fine|good)|no problem|i understand|i know",
    # "Order" alone may be the start of a new request, so it only backs up a yes.
    r"order|i'?m sure|i am sure",
)

CANCEL = re.compile(
    r"\bcanc(?:el|le)\w*\b|\bcall (?:it|the order|my order) off\b|\bcall off\b"
    r"|\bstop (?:the|my|this) order\b|\border (?:rok|radd)\b|\brok do\b"
)
DENIAL = r"(?:\w+n't|dont|didnt|shouldnt|do not|never(?! ?mind)|not|no need|without|mat)"
# A denial only reaches to the end of its clause, so "I don't want it, cancel my order" still asks.
# One without a comma doesn't count, since asking again is better than cancelling by mistake.
NOT_CANCEL = re.compile(
    rf"\b{DENIAL}\b[^,.;!?]*\bcanc"
    r"|\b(?:don't|dont|do not|never|mat) ?,"
    r"|\bcanc(?:el|le)\w*(?: order)? (?:mat|nahi|nahin|nhi|na)\b(?! chahiye)"
    r"|\b(?:cancellation|cancell?ed)\b"
    r"|\b(?:how|what|when|if|why|until|agar|jab)\b[^,.;!?]*\bcanc"
    # "Not yet, cancel only if it's late" leaves the order alone for now.
    r"|\bcanc[^.;!?]*\b(?:if|unless|when|once|after|agar|jab)\b"
    r"|\bnot yet\b|\babhi (?:nahi|nahin|nhi|mat)\b"
)

# Questions and offers that need an answer, with or without a question mark.
CHANGES = "add|change|find|get|look|make|pick|remove|replace|swap|switch|try"
OPEN = re.compile(
    r"\b(?:let me know|tell me|just say|say (?:yes|ok|okay|haan|the word)|reply (?:yes|ok|haan)"
    r"|want (?:me|it|to|an?|some|any|another|extra|the)|wanna|fancy|how about|what about"
    r"|(?:shall|should) (?:i|we)|(?:can|could) i"
    rf"|(?:i can|i could|i'?ll|i will) (?:also |then )?(?:{CHANGES})"
    r"|(?:would|do) you (?:like|want|prefer)"
    r"|if (?:you|you'd|the \w+)(?: would)? (?:like|want|prefer|rather)"
    r"|kya|bata(?:o|na|iye| do| dijiye|yein)|chahiye toh?"
    r"|(?:mil|kar|daal|badal|la) sakt[aei]|lo?ge|lenge|le ?lo|le ?lu(?:n)?"
    r"|(?:kar|daal|badal|laga) d(?:oo|u)n?)\b"
)
# "And" and "or" also join two names, as in "Regular and Combo versions", so they only start a
# clause when a subject, a verb or a request comes next.
AND_A_CLAUSE = (
    r"(?:and|or)\s+(?:i|i'?ll|i'?d|we|you|he|she|it|it's|they|this|that|there|there's"
    r"|is|are|was|has|have|had|can|could|will|would|may|might|should|shall|do|does|comes?|goes"
    r"|tell|let|just|say|want|how|what|which|if)\b"
)
CLAUSE_START = re.compile(
    rf"[,;:]\s*|\s[\N{{EN DASH}}\N{{EM DASH}}-]\s|\s(?=(?:so|but)\s|{AND_A_CLAUSE})",
    re.IGNORECASE,
)
# "Since the upma has nuts" is worth keeping without its first word. "If it's too hot" isn't.
REASON = re.compile(r"^(?:since|because|as)\s+", re.IGNORECASE)
NOT_FOUND = re.compile(
    r"(?:n['\N{RIGHT SINGLE QUOTATION MARK}]t|\bnot|\bcannot|\bno)"
    r" (?:\w+ ){0,2}(?:find|see|available)\b"
    r"|\b(?:nothing|none)\b|\bnah(?:i|in) mil",
    re.IGNORECASE,
)
# Diets, what isn't confirmed, what is closed, and what there is none of. Allergens are looked up.
OTHER_NEWS = re.compile(
    r"\b(?:diet\w*|veg|vegan|vegetarian|non-?veg|eggetarian|jain|contain\w*|allerg\w*"
    r"|(?:un)?confirm\w*|closed|bandh?|no|nahi|nahin|nhi)\b",
    re.IGNORECASE,
)
# Words that only lead up to what comes next, so they can't stand alone.
LEAD_IN = re.compile(
    r"(?:just )?(?:(?:a )?(?:heads[ -]up|note)|so you know|fyi|also|and|but|so|however|though|still"
    r"|by the way|waise)",
    re.IGNORECASE,
)
CONDITION = re.compile(r"(?:if|when|unless|in case)\b", re.IGNORECASE)


def phrases(patterns: tuple[str, ...]) -> str:
    return "|".join(f"(?:{pattern})" for pattern in patterns)


CLEAR_YES = re.compile(rf"(?:(?:{phrases((*YES, *FILLER))})(?: |$))+")
HAS_YES = re.compile(rf"(?:^| )(?:{phrases(YES)})(?= |$)")
HAS_ORDER = re.compile(rf"(?:^| )(?:{phrases(PLACE_THE_ORDER)})(?= |$)")
LAUGH = re.compile(r"(?:ha ?){2,}")


def is_clear_yes(message: str) -> bool:
    """Accept a yes given straight after a question. "ok" and "kar do" are enough here."""
    words = plain_words(message)
    return says_nothing_else(words) and HAS_YES.search(words) is not None


def is_order_command(message: str) -> bool:
    """Accept only a yes that names the order itself, for when the talk has moved on since."""
    words = plain_words(message)
    return says_nothing_else(words) and HAS_ORDER.search(words) is not None


def says_nothing_else(words: str) -> bool:
    return CLEAR_YES.fullmatch(words) is not None and LAUGH.fullmatch(words) is None


def plain_words(message: str) -> str:
    """Return the words in lower case, or nothing for a question or a long message."""
    if "?" in message or len(message) > MAX_LENGTH or has_other_symbols(message):
        return ""
    text = message.lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
    for hindi, latin in DEVANAGARI.items():
        text = text.replace(hindi, f" {latin} ")
    return " ".join(WORD.findall(text))


def has_other_symbols(message: str) -> bool:
    """Spot emoji and currency signs, since "yes" with a thumbs down isn't a yes."""
    return any(
        unicodedata.category(character) in {"So", "Sc"} and character not in YES_SYMBOLS
        for character in message
    )


def asks_to_cancel(message: str) -> bool:
    text = " ".join(message.lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'").split())
    return CANCEL.search(text) is not None and NOT_CANCEL.search(text) is None


def asks_something(text: str) -> bool:
    """Say whether a message leaves a question or an offer open."""
    plain = text.lower().replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
    return "?" in text or OPEN.search(plain) is not None


def without_questions(text: str) -> str:
    """Drop what asks something, but keep what is said before it and the lines of a list."""
    return keep_sentences(text, statement_in)


def without_budget(text: str) -> str:
    """Drop what is said about the budget, for a ticket on which code says it."""
    return keep_sentences(text, said_before_the_budget)


def keep_sentences(text: str, keep: Callable[[str], str]) -> str:
    """Cut every sentence with keep, which returns nothing to leave it out."""
    lines = []
    for line in text.strip().split("\n"):
        sentences = re.split(r"(?<=[.!?])\s+", line.rstrip())
        lines.append(" ".join(kept for sentence in sentences if (kept := keep(sentence))))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def statement_in(sentence: str) -> str:
    """Return "The upma has nuts." from "The upma has nuts, so shall I add an idli?"."""
    if not asks_something(sentence):
        return sentence
    clauses = find_clauses(sentence)
    # With no telling words, the question mark belongs to the last clause.
    asking = find_first(sentence, clauses, asks_something)
    return cut_before(sentence, clauses, len(clauses) - 1 if asking is None else asking)


def said_before_the_budget(sentence: str) -> str:
    """Return "It's spicy." from "It's spicy, and it goes over your ₹500 budget."."""
    if has_other_news(sentence):
        return sentence
    clauses = find_clauses(sentence)
    first = find_first(sentence, clauses, is_about_the_budget)
    return sentence if first is None else cut_before(sentence, clauses, first)


def has_other_news(sentence: str) -> bool:
    """Spot what must never be lost with the budget. Hearing about the budget twice does no harm."""
    return OTHER_NEWS.search(sentence) is not None or any(
        lookup(word) for word in meaningful_words(sentence)
    )


def is_about_the_budget(clause: str) -> bool:
    # "I couldn't find a biryani within your budget" is news about the biryani.
    return re.search(r"\bbudget", clause, re.IGNORECASE) is not None and not NOT_FOUND.search(
        clause
    )


def find_clauses(sentence: str) -> list[tuple[int, int]]:
    breaks = [(match.start(), match.end()) for match in CLAUSE_START.finditer(sentence)]
    ends, starts = [end for end, _ in breaks], [0, *(start for _, start in breaks)]
    return list(zip(starts, [*ends, len(sentence)], strict=True))


def find_first(
    sentence: str, clauses: list[tuple[int, int]], wanted: Callable[[str], bool]
) -> int | None:
    found = (index for index, (start, end) in enumerate(clauses) if wanted(sentence[start:end]))
    return next(found, None)


def cut_before(sentence: str, clauses: list[tuple[int, int]], index: int) -> str:
    """Keep what stands before a clause, as a sentence of its own."""
    if index == 0:
        return ""
    said = REASON.sub("", sentence[: clauses[index - 1][1]].strip(), count=1)
    if CONDITION.match(said) or LEAD_IN.fullmatch(said):
        return ""
    return f"{said[0].upper()}{said[1:]}."
