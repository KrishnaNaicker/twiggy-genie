"""Hindi words we can't read: when Genie asks, and what closes the question."""

import pytest

from app.domain.chat_limits import ChatLimits, find_limits
from tests.genie_chat import Diner, add, calls, preview, says
from tests.test_usual import order


def saved(message: str) -> ChatLimits:
    return ChatLimits().merge(find_limits(message))


async def stamps_on_a_ticket(diner: Diner) -> dict[str, bool]:
    shown = await diner.say("a dosa", calls(add()), calls(preview()))
    return {stamp["id"]: stamp["confirmed"] for stamp in shown.one("preview")["stamps"]}


# Only the thing that is refused, or the allergy, is worth a question.


@pytest.mark.parametrize(
    "message", ["कोई बात नहीं", "मैं दिल्ली में हूँ", "नहीं, रहने दो", "पिज़्ज़ा नहीं, बर्गर दो"]
)
async def test_everyday_words_go_straight_to_claude(diner: Diner, message: str) -> None:
    answer = await diner.say(message, says("Theek hai."))
    assert answer.ending == "answered"


@pytest.mark.parametrize(
    "answer",
    ["it's a city", "That's my friend's name", "it's not a food", "शहर है", "not an allergy"],
)
async def test_a_word_that_is_no_food_is_dropped_for_good(diner: Diner, answer: str) -> None:
    assert (await diner.say("शहद नहीं")).ending == "question"

    assert (await diner.say(answer, says("Theek hai."))).ending == "answered"

    assert await stamps_on_a_ticket(diner) == {}
    assert (await diner.say("शहद नहीं", says("Theek hai."))).ending == "answered"


@pytest.mark.parametrize("answer", ["hmm", "never mind", "what do you mean?", "make it two"])
async def test_an_unclear_answer_keeps_the_word(diner: Diner, answer: str) -> None:
    await diner.say("शहद नहीं")
    await diner.say(answer, says("Okay."))
    assert await stamps_on_a_ticket(diner) == {"शहद": False}


# An allergy stays open until that very word is answered or saved.


async def test_the_answer_and_a_new_limit_are_both_kept(diner: Diner) -> None:
    await diner.say("मुझे शहद से एलर्जी है")
    await diner.say("it's honey, and no dairy please", says("Noted."))

    assert (await diner.saved_chat())["limits"]["avoid"] == ["dairy", "honey"]
    assert await stamps_on_a_ticket(diner) == {"dairy": True, "honey": False}


async def test_claude_saving_something_else_does_not_close_the_question(diner: Diner) -> None:
    await diner.say("मुझे शहद से एलर्जी है")
    await diner.say(
        "I would rather not say, but I also avoid kiwi",
        calls(("save_limits", {"avoid": ["kiwi"]})),
        says("Noted."),
    )
    assert await stamps_on_a_ticket(diner) == {"kiwi": False, "शहद": False}


async def test_two_unread_words_are_asked_about_one_by_one(diner: Diner) -> None:
    first = await diner.say("मुझे शहद और कटहल से एलर्जी है")
    assert ("शहद" in first.text, "कटहल" in first.text) == (True, False)

    second = await diner.say("honey")
    assert (second.ending, "कटहल" in second.text) == ("question", True)
    assert await stamps_on_a_ticket(diner) == {"honey": False, "कटहल": False}


ALLERGY = "मेरे भाई को शहद से एलर्जी है"


@pytest.mark.parametrize(
    "reply",
    [
        *("send it to my office", "order from a different place", "Delhi", "it's a city"),
        *("that's my friend's name", "it's not a food", "not an allergy", "शहर है", "never mind"),
        *("chocolate shake", "extra napkins", "it's for my brother", "for my brother"),
        *("it's urgent", "that's all", "he's five", "my usual please", "gulab jamun", "raita"),
        *("butter chicken", "veg only", "no onion", "the thing bees make", "Chaat Corner"),
    ],
)
async def test_nothing_but_its_name_closes_an_allergy(diner: Diner, reply: str) -> None:
    assert (await diner.say(ALLERGY)).ending == "question"
    await diner.say(reply, says("Okay."))
    assert (await stamps_on_a_ticket(diner))["शहद"] is False


@pytest.mark.parametrize(
    "reply",
    ["honey for my brother", "it's honey for my brother", "he is allergic to honey", "honey"],
)
async def test_the_name_is_found_in_a_longer_reply(diner: Diner, reply: str) -> None:
    await diner.say(ALLERGY)
    await diner.say(reply, says("Noted."))
    assert (await diner.saved_chat())["limits"]["avoid"] == ["honey"]
    assert await stamps_on_a_ticket(diner) == {"honey": False}


@pytest.mark.parametrize(
    "reply", ["send it to my office", "order from a different place", "Delhi", "it's for my friend"]
)
async def test_a_refused_word_needs_a_direct_explanation_too(diner: Diner, reply: str) -> None:
    await diner.say("शहद नहीं")
    await diner.say(reply, says("Okay."))
    assert await stamps_on_a_ticket(diner) == {"शहद": False}


async def test_an_allergy_opens_a_dropped_word_again(diner: Diner) -> None:
    await diner.say("शहद नहीं")
    await diner.say("it's a city", says("Okay."))
    assert await stamps_on_a_ticket(diner) == {}

    again = await diner.say("मुझे शहद से एलर्जी है")

    assert (again.ending, "शहद" in again.text) == ("question", True)
    await diner.say("it's a city", says("Okay."))
    assert await stamps_on_a_ticket(diner) == {"शहद": False}


async def test_a_refused_word_that_turns_out_to_be_an_allergy_stays(diner: Diner) -> None:
    await diner.say("शहद नहीं")
    await diner.say(ALLERGY, says("Okay."))
    await diner.say("it's a city", says("Okay."))
    assert await stamps_on_a_ticket(diner) == {"शहद": False}


async def test_a_word_that_was_named_is_not_opened_twice(diner: Diner) -> None:
    await diner.say(ALLERGY)
    await diner.say("honey", says("Noted."))
    assert (await diner.say(ALLERGY, says("Haan, yaad hai."))).ending == "answered"
    assert await stamps_on_a_ticket(diner) == {"honey": False}


# Any allergy named in Hindi script is saved or asked about.


@pytest.mark.parametrize(
    ("message", "avoid"),
    [
        ("मुझे मशरूम से एलर्जी है", ["mushroom"]),
        ("मुझे प्याज से एलर्जी है", ["onion"]),
        ("प्याज और लहसुन से मुझे एलर्जी है", ["garlic", "onion"]),
        ("मुझे एलर्जी है टमाटर से", ["tomato"]),
        ("मुझे चावल की एलर्जी है", ["rice"]),
        ("मुझे दाल से एलर्जी है", ["dal"]),
        ("मशरूम खाने से मुझे खुजली होती है", ["mushroom"]),
        ("मुझे honey से एलर्जी है", ["honey"]),
        ("मुझे मूंगफली से एलर्जी है नहीं चाहिए", ["peanut"]),
    ],
)
def test_a_known_food_can_be_an_allergy_too(message: str, avoid: list[str]) -> None:
    assert saved(message).avoid == avoid


async def test_a_mushroom_allergy_reaches_the_ticket(diner: Diner) -> None:
    await diner.say("मुझे मशरूम से एलर्जी है", says("Theek hai."))
    assert await stamps_on_a_ticket(diner) == {"mushroom": False}


# Cancelling and an allergy in one message.


async def test_an_order_is_cancelled_and_the_allergy_is_asked_about(diner: Diner) -> None:
    order_id = await order(diner, add())

    answer = await diner.say(
        "ऑर्डर कैंसल कर दो, मुझे शहद से एलर्जी है",
        calls(("cancel_order", {"order_id": order_id})),
        says("Aapka order cancel ho gaya."),
    )

    latest = await diner.latest_order()
    assert latest is not None
    assert latest["status"] == "CANCELLED"
    assert answer.ending == "question"
    assert "cancel ho gaya" in answer.text
    assert "शहद" in answer.text
    await diner.say("honey", says("Noted."))
    assert (await diner.saved_chat())["limits"]["avoid"] == ["honey"]


async def test_if_the_question_did_not_fit_it_comes_next(diner: Diner) -> None:
    await diner.say(
        "ऑर्डर कैंसल कर दो, मुझे शहद से एलर्जी है",
        calls(("ask_user", {"question": "Kaunsa order?"})),
    )
    asked = await diner.say("the last one please")
    assert (asked.ending, "शहद" in asked.text) == ("question", True)
