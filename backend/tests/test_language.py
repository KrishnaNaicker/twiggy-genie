"""Which language a chat is in, decided by code and kept through short answers."""

import json

import pytest

from app.domain.language import Language, find_language
from app.settings import REPO_ROOT
from seed.load import read_rows
from tests.genie_chat import Diner, order_dosa, says

DATASET = REPO_ROOT / "twiggy_genie_v1"


@pytest.mark.parametrize(
    "message",
    [
        *("kuch teekha 300 ke andar, peanut nahi", "mujhe ek dosa chahiye", "peanut nahi"),
        *("raita bhi daal do", "yeh kitna teekha hai?", "isko badal do", "kal wala phir se"),
        *("मूंगफली नहीं", "मुझे डोसा चाहिए", "can i get kuch halka, zyada teekha nahi"),
    ],
)
def test_hinglish_is_noticed(message: str) -> None:
    assert find_language(message, "en") == "hinglish"


@pytest.mark.parametrize(
    "message",
    [
        *("I want a dosa", "make it two", "something spicy under 300", "is it spicy?"),
        *("no peanuts please, I'm vegetarian", "swap it for something milder"),
    ],
)
def test_english_is_noticed(message: str) -> None:
    assert find_language(message, "hinglish") == "en"


@pytest.mark.parametrize("current", ["en", "hinglish"])
@pytest.mark.parametrize(
    "message",
    [
        *("haan", "haan ji", "ok", "yes", "theek hai", "kar do", "order kar do", "हाँ", "ठीक है"),
        *("nahi", "abhi nahi", "haan nahi", "no", "2", "500", "do", "ek", "paneer tikka", "👍"),
        *("masala dosa", "chow mein", "daal", "main course", "place it", "do plate biryani"),
    ],
)
def test_short_answers_and_dish_names_change_nothing(message: str, current: Language) -> None:
    assert find_language(message, current) == current


def test_no_dish_or_restaurant_name_changes_the_language() -> None:
    names = {
        row["name"]
        for name in ("dishes.json", "restaurants.json")
        for row in read_rows(DATASET / name)
    }
    assert [name for name in names if find_language(name, "en") != "en"] == []


def test_none_of_the_sample_requests_in_english_is_taken_for_hinglish() -> None:
    said = [intent["text"] for intent in read_rows(DATASET / "intents.json")]
    assert len(said) == 40
    assert [text for text in said if find_language(text, "en") != "en"] == []


async def test_the_language_stays_through_a_yes_and_a_reload(diner: Diner) -> None:
    first = await diner.say("mujhe kuch teekha chahiye", says("Dosa?"))
    assert first.names[0] == "language"
    assert first.one("language") == {"language": "hinglish"}

    second = await diner.say("haan", says("Theek hai."))
    assert "language" not in second.names
    assert (await diner.saved_chat())["language"] == "hinglish"

    back = await diner.say("I want it milder please", says("Sure."))
    assert back.one("language") == {"language": "en"}


async def test_claude_is_told_only_in_a_hinglish_chat(diner: Diner) -> None:
    await order_dosa(diner)
    assert "reply_in" not in json.dumps(diner.model.requests[-1].messages)
    assert (await diner.saved_chat())["language"] == "en"

    await diner.say("thoda kam teekha chahiye", says("Theek hai."))
    assert "Hinglish in Latin letters" in json.dumps(diner.model.requests[-1].messages[-1])
