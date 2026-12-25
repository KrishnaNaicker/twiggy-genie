"""Hindi script has to mean the same to the code as the same words in Latin letters."""

import json
from typing import Any

import pytest

from app.agent.limited_shop import in_english
from app.agent.shop import ToolFailure
from app.domain.allergens import lookup
from app.domain.chat_limits import (
    ALLERGEN_WORDS,
    ChatLimits,
    allergens_to_point_out,
    find_limits,
    find_unread_limits,
)
from app.domain.consent import asks_to_cancel, is_clear_yes, is_order_command
from app.domain.hindi import LATIN, WORDS, spell, to_latin, unknown_words
from app.domain.word_answers import read_word_answer
from tests.genie_chat import IDLI, LEMON_RICE, Diner, add, calls, order_dosa, preview, says


def test_every_spelling_belongs_to_one_word() -> None:
    owners = {(spell(word), latin) for latin, words in WORDS.items() for word in words.split()}
    assert len(owners) == len(LATIN)


@pytest.mark.parametrize("text", ["Yes, place it.", "ek dosa ₹300", "caf\u00e9 cafe\u0301", ""])
def test_text_without_hindi_is_left_alone(text: str) -> None:
    assert to_latin(text) == text


def test_only_words_of_agreement_are_a_yes() -> None:
    """The word lists keep growing, and none of the new words may turn into a yes by accident."""
    agree = {word for words in WORDS.values() for word in words.split() if is_clear_yes(word)}
    assert agree == {
        *("हाँ", "हान", "हा", "जी", "ठीक", "ओके", "ओक", "यस", "येस", "श्योर", "शुअर", "डन"),
        *("कन्फर्म", "कनफर्म", "बिल्कुल", "बिलकुल", "पक्का", "चलेगा", "करो", "करदो"),
    }


def test_dal_is_a_food_and_daal_is_a_verb() -> None:
    assert to_latin("दाल डाल दो") == "dal daal do"
    assert saved("मूंगफली मत डाल").food_rules.allergens == ["peanut"]
    assert saved("मूंगफली ना डाल देना").food_rules.allergens == ["peanut"]
    assert find_limits("दाल मखनी दो") == find_limits("दाल नहीं चाहिए") == ChatLimits()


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
        # These three were asked for by name.
        *("हाँ लेकिन रुको", "अभी नहीं", "मत करो"),
        *("नहीं", "नही", "ना", "न", "नो", "जी नहीं", "हाँ नहीं", "हाँ मत", "ठीक नहीं है"),
        *("अभी मत करो", "ऑर्डर मत करो", "ऑर्डर नहीं", "रुको", "हाँ रुको", "हाँ पर रुको"),
        *("हाँ लेकिन दो प्लेट", "हाँ दो", "हाँ मूंगफली नहीं", "हाँ मूंगफली", "हाँ बाद में"),
        *(
            "ठीकठाक",
            "सब ठीकठाक",
            "जीरा",
            "जीरा राइस",
            "हाँ जीरा राइस",
            "ठीक है क्या",
            "क्या",
            "हाँ?",
            "कर दो कैंसल",
        ),
        *("कैंसल कर दो", "हा हा हा", "ऑर्डर", "प्लीज़", "अभी", "दो", "मगर हाँ", "हाँ 👎"),
        # Words we don't know, and marks without a letter.
        *("ठीक है रहने दो", "रहने दो", "कर दो ना", "हाँ मगर एक और", "मत कर दो", "हाँ पर अभी नहीं"),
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


# Every allergen word the chat knows, in each Hindi spelling we have for it.
ALLERGENS = [
    (word, allergen)
    for latin, words in WORDS.items()
    if latin in ALLERGEN_WORDS
    for allergen in [sorted(lookup(latin))]
    for word in words.split()
]
SPELLINGS = [
    *("मूंगफली", "मूँगफली", "मुंगफली", "मुँगफली", "मूङ्गफली", "मूंगफलियाँ", "पीनट", "पिनट्स"),
    *("मूंग फली",),
]


def saved(message: str) -> ChatLimits:
    return ChatLimits().merge(find_limits(message))


def test_every_menu_allergen_can_be_said_in_hindi() -> None:
    covered = {allergen for _, allergens in ALLERGENS for allergen in allergens}
    assert covered == {"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"}


@pytest.mark.parametrize(("word", "allergens"), ALLERGENS)
@pytest.mark.parametrize(
    "sentence",
    [
        *("{} नहीं", "{} नहीं।", "{} नहीं चाहिए", "मुझे {} नहीं चाहिए", "{} मुझे नहीं चाहिए"),
        *("बिना {}", "बिना {} के कुछ दो", "{} के बिना", "{} के बिना कुछ तीखा दो"),
        *("{} मत डालना", "{} ना डालना", "{} वाला कुछ नहीं", "{} बिल्कुल नहीं", "नो {}"),
        *("{} से एलर्जी है", "मुझे {} से एलर्जी है", "{} से मुझे एलर्जी है", "मुझे {} की एलर्जी है"),
        *("मुझे एलर्जी है {} से", "मैं {} नहीं खाता", "मैं {} नहीं खाती हूँ", "कुछ तीखा दो, {} नहीं"),
        *("मैं {} खा नहीं सकता", "मैं {} खाता नहीं हूँ", "मुझे {} वाली कोई चीज़ नहीं चाहिए"),
        *("जिसमें {} हो वो मत देना", "उसमें {} ना हो", "{} नहीं होनी चाहिए", "{} छोड़कर कुछ भी"),
        *("{} के अलावा कुछ भी", "मेरे बेटे को {} से एलर्जी है", "{} अवॉइड करना"),
        *("क्या बिना {} के कुछ मिलेगा?", "{} नहीं। तीन सौ के अंदर।", "{} से परहेज है"),
    ],
)
def test_every_allergen_is_kept_out_in_every_common_wording(
    word: str, allergens: list[str], sentence: str
) -> None:
    assert saved(sentence.format(word)).food_rules.allergens == allergens


@pytest.mark.parametrize("word", SPELLINGS)
def test_peanut_in_every_spelling(word: str) -> None:
    assert saved(f"{word} नहीं").food_rules.allergens == ["peanut"]
    assert saved(f"मुझे {word} से एलर्जी है").food_rules.allergens == ["peanut"]


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("दूध और अंडा नहीं", {"avoid": ["doodh", "anda"]}),
        ("मूंगफली या काजू मत डालना", {"avoid": ["moongphali", "kaju"]}),
        ("पनीर से एलर्जी है", {"avoid": ["paneer"]}),
        ("मुझे दूध अंडा काजू कुछ नहीं चाहिए", {"avoid": ["kaju", "anda", "doodh"]}),
        ("ड्राई फ्रूट नहीं", {"avoid": ["treenut"]}),
        ("सी फूड से एलर्जी है", {"avoid": ["seafood"]}),
        ("मछली नहीं", {"avoid": ["fish"]}),
        ("तिल से एलर्जी है", {"avoid": ["sesame"]}),
        ("कुछ तीखा ३०० के अंदर, मूंगफली नहीं", {"max_total": 300, "avoid": ["moongphali"]}),
        ("300 रुपये से कम", {"max_total": 300}),
        ("30 मिनट में चाहिए", {"max_eta_minutes": 30}),
    ],
)
def test_other_limits(message: str, expected: dict[str, Any]) -> None:
    assert find_limits(message).model_dump(exclude_defaults=True) == expected


@pytest.mark.parametrize(
    ("message", "diet"),
    [
        ("मैं शाकाहारी हूँ", "veg"),
        ("मैं शाकाहारी हूं।", "veg"),
        ("हम शाकाहारी हैं", "veg"),
        ("शुद्ध शाकाहारी", "veg"),
        ("मैं वेज हूँ", "veg"),
        ("सिर्फ वेज", "veg"),
        ("मैं प्योर वेज हूँ", "veg"),
        ("मैं मांस नहीं खाता", "veg"),
        ("नॉनवेज नहीं चाहिए", "veg"),
        ("नॉन वेज नहीं", "veg"),
        ("मैं जैन हूँ", "jain"),
        ("हम जैन हैं", "jain"),
        ("मैं एगेटेरियन हूँ", "eggetarian"),
        ("मैं मीट मछली कुछ नहीं खाता", "veg"),
        ("हम लोग शाकाहारी हैं", "veg"),
        ("मेरा परिवार जैन है", "jain"),
        ("main shakahari hoon", "veg"),
        ("sirf veg", "veg"),
        ("main non veg nahi khata", "veg"),
    ],
)
def test_diets(message: str, diet: str) -> None:
    assert find_limits(message).diet == diet


@pytest.mark.parametrize(
    "message",
    [
        *("मूंगफली चिक्की चाहिए", "अंडा बिरयानी दो", "मैं शाकाहारी नहीं हूँ", "क्या यह वेज है?"),
        *("क्या इसमें दूध नहीं है", "इसमें दूध नहीं है क्या", "सिर्फ अंडा नहीं, चिकन भी"),
        *("मुझे मूंगफली से एलर्जी नहीं है", "यहाँ नॉनवेज नहीं मिलता", "पनीर नहीं", "दो प्लेट कर दो"),
        *("कुछ अच्छा दो", "मुझे चिकन चाहिए", "कोई चीज़ नहीं", "नॉनवेज खाना चाहिए"),
        *("नॉन वेज खाना चाहिए", "इसमें मूंगफली तो नहीं है", "रोटी नहीं चावल दो"),
    ],
)
def test_questions_and_plain_orders_set_nothing(message: str) -> None:
    assert find_limits(message) == ChatLimits()


def test_a_named_allergen_is_pointed_out_on_the_ticket() -> None:
    assert allergens_to_point_out("Lemon Rice", ["मूंगफली खाने से गला सूज जाता है"]) == {"peanut"}
    assert allergens_to_point_out("Peanut Chikki", ["पीनट चिक्की चाहिए"]) == set()


@pytest.mark.parametrize(
    ("message", "unread"),
    [
        ("सिंघाड़ा नहीं", ["सिंघाड़ा"]),
        ("मुझे सिंघाड़े से एलर्जी है", ["सिंघाड़े"]),
        ("मूंगफली और सिंघाड़ा नहीं चाहिए", ["सिंघाड़ा"]),
        ("बिना कटहल के कुछ दो", ["कटहल"]),
        ("मैं फलाहारी हूँ", ["फलाहारी"]),
        ("सिर्फ फलाहारी", ["फलाहारी"]),
        # Nothing here can be a limit, or every word is known.
        ("सिंघाड़ा चाहिए", []),
        ("मूंगफली नहीं", []),
        ("मुझे कुछ तीखा चाहिए, प्याज नहीं", []),
        ("मैं भूखा हूँ", []),
        ("मुझे समझ नहीं आ रहा क्या खाऊं", []),
        ("ये नहीं दूसरा वाला दिखाओ", []),
        ("no singhada", []),
    ],
)
def test_a_limit_we_cannot_read_is_noticed(message: str, unread: list[str]) -> None:
    assert find_unread_limits(message) == unread


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("peanut", {"avoid": ["peanut"]}),
        ("It's peanuts", {"avoid": ["peanut"]}),
        ("मूंगफली", {"avoid": ["peanut"]}),
        ("paneer", {"avoid": ["dairy"]}),
        ("fish", {"avoid": ["fish"]}),
        ("प्याज", {"avoid": ["onion"]}),
        ("honey", {"avoid": ["honey"]}),
        ("yes, it's honey please", {"avoid": ["honey"]}),
        ("no, honey", {"avoid": ["honey"]}),
        ("matlab water chestnut", {"avoid": ["water chestnut"]}),
        ("honey and jackfruit", {"avoid": ["honey", "jackfruit"]}),
        ("kiwi fruit", {"avoid": ["kiwi fruit"]}),
        ("oh sorry, raw honey", {"avoid": ["honey"]}),
        ("strawberries", {"avoid": ["strawberries"]}),
        ("vegetarian", {"diet": "veg"}),
        ("it's jain", {"diet": "jain"}),
    ],
)
def test_the_english_word_is_read(answer: str, expected: dict[str, Any]) -> None:
    kind, limits = read_word_answer(answer)
    assert (kind, limits.model_dump(exclude_defaults=True)) == ("named", expected)


@pytest.mark.parametrize(
    "answer",
    [
        *("it's a city", "it is my brother's name", "it's Delhi", "not a food", "शहर है"),
        *("it's not an allergy", "I'm not allergic, no allergy", "एलर्जी नहीं है", "खाने की चीज़ नहीं है"),
    ],
)
def test_what_is_no_food_is_understood(answer: str) -> None:
    assert read_word_answer(answer).kind == "not_food"


@pytest.mark.parametrize(
    "answer",
    [
        *(
            "कुछ नहीं",
            "ok",
            "haan",
            "never mind",
            "skip it",
            "masala dosa",
            "veg thali",
            "make it two",
        ),
        *(
            "make it two",
            "show me rice",
            "it's not a food but I can't eat it",
            "सिंघाड़ा",
            "पता नहीं",
            "?",
            "hmm",
        ),
    ],
)
def test_anything_else_is_unclear(answer: str) -> None:
    assert read_word_answer(answer).kind == "unclear"


def test_claude_may_not_save_a_word_that_matches_no_menu() -> None:
    assert in_english(["मूंगफली", "kiwi"]) == ["moongphali", "kiwi"]
    with pytest.raises(ToolFailure) as refused:
        in_english(["सिंघाड़ा"])
    assert refused.value.code == "NOT_IN_ENGLISH"


# Whole chats, with a model that ignores what the user said.


async def test_a_hindi_allergy_blocks_the_dish_whatever_the_model_does(diner: Diner) -> None:
    answer = await diner.say(
        "मूंगफली नहीं", calls(add(LEMON_RICE)), calls(add(IDLI)), calls(preview("Idli."))
    )

    assert answer.failures == ["CHAT_LIMIT"]
    stamps = [stamp["label"] for stamp in answer.one("preview")["stamps"]]
    assert stamps == ["Bina peanut"]


async def test_a_hindi_diet_blocks_the_dish_whatever_the_model_does(diner: Diner) -> None:
    answer = await diner.say("मैं शाकाहारी हूँ", calls(add("D0002")), says("No."))
    assert answer.failures == ["CHAT_LIMIT"]


@pytest.mark.parametrize("message", ["हाँ लेकिन रुको", "अभी नहीं", "मत करो"])
async def test_these_never_place_an_order(diner: Diner, message: str) -> None:
    await order_dosa(diner)
    await diner.say(message, says("Theek hai."))
    assert await diner.latest_order() is None


async def test_a_hindi_yes_places_the_order(diner: Diner) -> None:
    await order_dosa(diner)
    assert (await diner.say("हाँ, कर दो।")).ending == "ordered"


async def test_an_unreadable_allergy_is_asked_about_without_the_model(diner: Diner) -> None:
    asked = await diner.say("कुछ तीखा दो, सिंघाड़ा नहीं")
    assert (asked.ending, asked.tools) == ("question", [])
    assert "सिंघाड़ा" in asked.text
    assert "English mein kya kehte hain?" in asked.text

    await diner.say("peanut", calls(add(LEMON_RICE)), says("Not that one."))
    assert (await diner.saved_chat())["limits"]["avoid"] == ["peanut"]
    assert await diner.cart_total() == 0


async def test_an_english_word_we_do_not_know_is_saved_as_it_is(diner: Diner) -> None:
    await diner.say("सिंघाड़ा नहीं")
    shown = await diner.say("water chestnut", calls(add()), calls(preview()))

    [stamp] = shown.one("preview")["stamps"]
    assert (stamp["id"], stamp["confirmed"]) == ("water chestnut", False)


async def test_an_answer_only_claude_can_read_comes_with_a_note(diner: Diner) -> None:
    await diner.say("सिंघाड़ा नहीं")
    await diner.say("the thing that grows in ponds, you know", says("Okay."))
    assert "save it with save_limits" in json.dumps(diner.model.requests[0].messages[-1])

    # Claude didn't, so the word stays on the ticket.
    shown = await diner.say("a dosa", calls(add()), calls(preview()))
    [stamp] = shown.one("preview")["stamps"]
    assert (stamp["id"], stamp["confirmed"]) == ("सिंघाड़ा", False)


@pytest.mark.parametrize("answer", ["पता नहीं", "ok", "सिंघाड़ा"])
async def test_without_an_answer_the_ticket_says_not_confirmed(diner: Diner, answer: str) -> None:
    await diner.say("सिंघाड़ा नहीं")

    shown = await diner.say(answer, calls(add()), calls(preview()))

    [stamp] = shown.one("preview")["stamps"]
    assert (stamp["label"], stamp["confirmed"]) == ("Bina सिंघाड़ा", False)
    assert "UNVERIFIED_ALLERGENS" in [need["id"] for need in shown.one("preview")["needs"]]


async def test_an_old_ticket_cannot_be_ordered_past_an_unreadable_allergy(diner: Diner) -> None:
    ticket = (await order_dosa(diner)).one("preview")
    asked = await diner.say("सिंघाड़ा से एलर्जी है")
    # The cart event is what takes the old ticket off the screen.
    assert "cart" in asked.names

    pressed = await diner.press_order(ticket["confirmation_id"])

    assert pressed.ending == "awaiting_yes"
    assert "Confirm nahi hai: सिंघाड़ा" in pressed.text
    assert await diner.latest_order() is None


async def test_claude_has_to_save_hindi_limits_in_english(diner: Diner) -> None:
    answer = await diner.say(
        "hello",
        calls(("save_limits", {"avoid": ["सिंघाड़ा"]})),
        calls(("search_restaurants", {"avoid": ["सिंघाड़ा"]})),
        calls(("save_limits", {"avoid": ["मूंगफली"]})),
        says("Noted."),
    )
    assert answer.failures == ["NOT_IN_ENGLISH", "NOT_IN_ENGLISH"]
    assert (await diner.saved_chat())["limits"]["avoid"] == ["peanut"]
