"""Read Hindi script as the Latin words that the chat's rules already know.

"मूंगफली नहीं" becomes "moongphali nahi", so one set of rules covers both scripts. Words that aren't
in here stay in Hindi, which lets the rules see that they don't know them.

Only the chat and the website's profile form use this. The MCP server doesn't.
"""

import re
import unicodedata

LETTERS = "\u0900-\u0963\u0970-\u097f\u200c\u200d"
WORD = re.compile(f"[{LETTERS}]+")
DIGITS_AND_STOPS = str.maketrans("०१२३४५६७८९।॥", "0123456789..")
# The dot under a letter and the invisible joiners change nothing about which word it is.
IGNORED = re.compile("[\u093c\u200c\u200d]")
# The same nasal sound is written as a dot, a moon or half a letter: अंडा, अँडा, अण्डा.
NASAL = re.compile("\u0901|[ङञणनम]\u094d(?=[क-ह])")
SHORT_VOWELS = str.maketrans("ूी", "ुि")

# Each Latin word, with the ways to write it. Nasals and long vowels are evened out by spell().
WORDS = {
    # Yes, and what goes with it.
    "haan": "हाँ हान",
    "ha": "हा",
    "ji": "जी",
    "theek": "ठीक",
    "hai": "है",
    "ok": "ओके ओक ओके",
    "yes": "यस येस",
    "sure": "श्योर शुअर",
    "done": "डन",
    "confirm": "कन्फर्म कनफर्म",
    "bilkul": "बिल्कुल बिलकुल",
    "pakka": "पक्का",
    "chalega": "चलेगा",
    "order": "ऑर्डर आर्डर ओर्डर",
    "place": "प्लेस",
    "kar": "कर",
    "karo": "करो",
    "kardo": "करदो",
    "bhej": "भेज",
    "manga": "मंगा",
    "mangwa": "मंगवा",
    "do": "दो",
    "de": "दे",
    "dijiye": "दीजिए दीजिये",
    "please": "प्लीज प्लीस",
    "thanks": "थैंक्स धन्यवाद शुक्रिया",
    "bhai": "भाई",
    "yaar": "यार",
    "abhi": "अभी",
    # No, not yet, and calling it off.
    "nahi": "नहीं नही",
    "na": "ना न",
    "mat": "मत",
    "no": "नो",
    "lekin": "लेकिन",
    "par": "पर",
    "magar": "मगर",
    "ruko": "रुको रुकिए रुकिये",
    "cancel": "कैंसल कैंसिल कैंसेल कैन्सिल रद्द",
    "rok": "रोक",
    "agar": "अगर",
    "jab": "जब",
    "kaise": "कैसे",
    "kab": "कब",
    "kyon": "क्यों",
    "kya": "क्या",
    "baad": "बाद",
    "mein": "में",
}


def spell(word: str) -> str:
    """Even out the ways to write one word, so that मूँगफली and मुंगफली are the same."""
    plain = IGNORED.sub("", unicodedata.normalize("NFC", word))
    return NASAL.sub("\u0902", plain).translate(SHORT_VOWELS)


LATIN = {spell(word): latin for latin, words in WORDS.items() for word in words.split()}


def to_latin(text: str) -> str:
    """Write the Hindi words we know in Latin letters. Text without Hindi comes back as it was."""
    if not has_hindi(text):
        return text
    return WORD.sub(lambda word: LATIN.get(spell(word[0]), word[0]), text).translate(
        DIGITS_AND_STOPS
    )


def has_hindi(text: str) -> bool:
    return re.search("[\u0900-\u097f]", text) is not None


def unknown_words(text: str) -> list[str]:
    """List the Hindi words we can't read."""
    return [word for word in WORD.findall(to_latin(text)) if has_hindi(word)]
