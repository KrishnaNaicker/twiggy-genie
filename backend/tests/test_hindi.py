"""Hindi script has to mean the same to the code as the same words in Latin letters."""

import pytest

from app.domain.consent import asks_to_cancel, is_clear_yes, is_order_command
from app.domain.hindi import LATIN, WORDS, spell, to_latin, unknown_words


def test_every_spelling_belongs_to_one_word() -> None:
    owners = {(spell(word), latin) for latin, words in WORDS.items() for word in words.split()}
    assert len(owners) == len(LATIN)


@pytest.mark.parametrize("text", ["Yes, place it.", "ek dosa ₹300", "caf\u00e9 cafe\u0301", ""])
def test_text_without_hindi_is_left_alone(text: str) -> None:
    assert to_latin(text) == text


def test_only_whole_words_are_read() -> None:
    # "जी" is a yes, and "जीरा" is cumin.
    assert to_latin("जी, २ डोडो।") == "ji, 2 डोडो."
    assert unknown_words("जी, २ डोडो।") == ["डोडो"]


@pytest.mark.parametrize("word", ["हाँ", "हां", "ह\u093eँ\u200d"])
def test_marks_that_look_the_same_are_the_same(word: str) -> None:
    assert to_latin(word) == "haan"


@pytest.mark.parametrize(
    "message",
    [
        *("हाँ", "हां", "हाँ।", "हाँ जी", "जी हाँ", "जी", "ठीक है", "ठीक है।", "ठीक है, कर दो"),
        *("कर दो", "करदो", "कर दीजिए", "हाँ करो", "ओके", "यस", "येस प्लीज़", "बिल्कुल", "पक्का"),
        *("हाँ भाई कर दो", "अभी कर दो", "मंगवा दो", "haan कर दो"),
    ],
)
def test_a_yes(message: str) -> None:
    assert is_clear_yes(message)
    assert not is_order_command(message)


@pytest.mark.parametrize(
    "message", ["ऑर्डर कर दो", "हाँ ऑर्डर कर दो", "ऑर्डर करो", "ऑर्डर कर दीजिए", "ऑर्डर कन्फर्म कर दो"]
)
def test_an_order_command(message: str) -> None:
    assert is_order_command(message)
    assert is_clear_yes(message)


@pytest.mark.parametrize(
    "message",
    [
        # Krishna's three.
        *("हाँ लेकिन रुको", "अभी नहीं", "मत करो"),
        *("नहीं", "नही", "ना", "न", "नो", "जी नहीं", "हाँ नहीं", "हाँ मत", "ठीक नहीं है"),
        *("अभी मत करो", "ऑर्डर मत करो", "ऑर्डर नहीं", "रुको", "हाँ रुको", "हाँ पर रुको"),
        *("हाँ लेकिन दो प्लेट", "हाँ दो", "हाँ मूंगफली नहीं", "हाँ मूंगफली", "हाँ बाद में"),
        *("जीरा", "जीरा राइस", "हाँ जीरा राइस", "ठीक है क्या", "क्या", "हाँ?", "कर दो कैंसल"),
        *("कैंसल कर दो", "हा हा हा", "ऑर्डर", "प्लीज़", "अभी", "दो", "मगर हाँ", "हाँ 👎"),
        # Words we don't know, and marks without a letter.
        *("हाँ ठहरिए", "ठहरिए", "हाँ डोडो", "ा", "हाँ ा"),
    ],
)
def test_never_a_yes(message: str) -> None:
    assert not is_clear_yes(message)
    assert not is_order_command(message)


@pytest.mark.parametrize("yes", ["हाँ", "ठीक है", "ऑर्डर कर दो"])
@pytest.mark.parametrize("letter", [chr(code) for code in range(0x0900, 0x0964)])
def test_nothing_unknown_can_hide_behind_a_yes(yes: str, letter: str) -> None:
    assert not is_clear_yes(f"{yes} {letter}{letter}")


@pytest.mark.parametrize(
    "message",
    ["कैंसल कर दो", "ऑर्डर कैंसिल कर दो", "मेरा ऑर्डर कैंसल करो", "रद्द कर दो", "ऑर्डर रोक दो"],
)
def test_asking_to_cancel(message: str) -> None:
    assert asks_to_cancel(message)


@pytest.mark.parametrize(
    "message",
    [
        *("कैंसल मत करो", "कैंसल नहीं करना", "मत कैंसल करो", "कैसे कैंसल करूँ", "कब तक कैंसल होगा"),
        *("अगर देर हो तो कैंसल कर देना", "अभी नहीं, बाद में कैंसल करेंगे", "हाँ", "रुको"),
    ],
)
def test_not_asking_to_cancel(message: str) -> None:
    assert not asks_to_cancel(message)
