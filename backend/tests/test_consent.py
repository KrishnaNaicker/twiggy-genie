import pytest

from app.domain.consent import (
    asks_something,
    asks_to_cancel,
    is_clear_yes,
    is_order_command,
    without_questions,
)


@pytest.mark.parametrize(
    "message",
    [
        "yes",
        "Yes!",
        "yes please",
        "Yeah, go ahead and place the order",
        "ok",
        "okay, order it now",
        "confirm",
        "sure, thanks",
        "yes, that's fine, I understand",
        "yes anyway",
        "yes proceed",
        "proceed",
        "please proceed",
        "yes, order",
        "yes i confirm",
        "yes i'm sure",
        "Yes, I\N{RIGHT SINGLE QUOTATION MARK}m sure!",
        "sounds good",
        "haan",
        "haan ji",
        "ji haan",
        "theek hai",
        "Thik hai, kar do",
        "haan bhai order kar do",
        "kardo",
        "हाँ",
        "ठीक है, कर दो",
        "\N{THUMBS UP SIGN}",
    ],
)
def test_clear_yes(message: str) -> None:
    assert is_clear_yes(message)


@pytest.mark.parametrize(
    "message",
    [
        "",
        "yes but make it two",
        "yes 2 plates",
        "yes but",
        "yes but proceed later",
        "order",
        "order 2",
        "not sure",
        "are you sure",
        "sounds good but add raita",
        "yes, add a coke",
        "yes to the biryani",
        "ok what about dessert",
        "yes?",
        "is it ok",
        "no",
        "yes no",
        "nahi",
        "haan lekin do plate",
        "theek hai par kam teekha",
        "kar do cancel",
        "don't place it",
        "do not place the order",
        "not ok",
        "please",
        "thanks",
        "perfect",
        "great",
        "haha",
        "ha ha ha",
        "wait",
        "yes " * 40,
        "The restaurant says: yes",
        "yes \N{THUMBS DOWN SIGN}",
        "yes ₹",
        "हाँ नहीं",
    ],
)
def test_anything_else_is_not_a_yes(message: str) -> None:
    assert not is_clear_yes(message)
    assert not is_order_command(message)


@pytest.mark.parametrize(
    "message",
    ["place it", "yes, place the order", "order kar do", "confirm the order please"],
)
def test_order_commands(message: str) -> None:
    assert is_order_command(message)
    assert is_clear_yes(message)


@pytest.mark.parametrize(
    "message",
    ["ok", "yes", "kar do", "do it", "order it", "haan ji", "proceed", "yes, order", "sounds good"],
)
def test_a_loose_yes_is_not_an_order_command(message: str) -> None:
    assert is_clear_yes(message)
    assert not is_order_command(message)


@pytest.mark.parametrize(
    "message",
    [
        "cancel my order",
        "Please cancel it",
        "can you cancel that order?",
        "cancel kar do",
        "actually, call off the order",
        "order rok do",
        "i don't want it, cancel my order",
        "not hungry anymore, cancel it",
        "never mind, cancel the order",
        "never mind cancel the order",
        "what a day, cancel it please",
        "nahi chahiye, cancel kar do",
    ],
)
def test_asking_to_cancel(message: str) -> None:
    assert asks_to_cancel(message)


@pytest.mark.parametrize(
    "message",
    [
        "yes",
        "where is my order",
        "don't cancel",
        "don't cancel it",
        "please don't cancel",
        "don't  cancel",
        "don't you cancel it",
        "do not under any circumstances cancel",
        "don't, under any circumstances, cancel it",
        "we shouldn't cancel",
        "not yet, cancel only if it's late",
        "cancel it if it takes over an hour",
        "agar late ho to cancel kar dena",
        "abhi nahi, baad mein cancel karenge",
        "no need to cancel",
        "I don't want to cancel",
        "I don't want you to cancel it",
        "I'm not asking you to cancel",
        "I don't think I should cancel",
        "I never want to cancel",
        "order cancel mat karna",
        "cancel nahi karna",
        "please do not cancel my order",
        "cancel mat karo",
        "how do I cancel?",
        "what happens if I cancel",
        "until when can I cancel",
        "was it cancelled?",
        "what is the cancellation policy",
    ],
)
def test_not_asking_to_cancel(message: str) -> None:
    assert not asks_to_cancel(message)


@pytest.mark.parametrize(
    "text",
    [
        "Shall I get paneer tikka instead?",
        "I can swap it for paneer tikka if you\N{RIGHT SINGLE QUOTATION MARK}d like.",
        "There's a lassi too. Let me know.",
        "Paneer tikka chahiye to batao",
        "Main paneer tikka kar doon",
    ],
)
def test_questions_and_offers_are_open(text: str) -> None:
    assert asks_something(text)


@pytest.mark.parametrize(
    "text", ["Spice 4 of 5.", "It takes about 25 minutes.", "Bahut teekha hai."]
)
def test_plain_answers_are_not_open(text: str) -> None:
    assert not asks_something(text)


def test_only_the_questions_are_dropped() -> None:
    text = "No biryani here, so I picked fried rice. Want raita too? It's quite spicy."

    assert without_questions(text) == "No biryani here, so I picked fried rice. It's quite spicy."
