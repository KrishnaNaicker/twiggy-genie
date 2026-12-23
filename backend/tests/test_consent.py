import pytest

from app.domain.consent import asks_to_cancel, is_clear_yes, is_order_command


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


@pytest.mark.parametrize("message", ["ok", "yes", "kar do", "do it", "order it", "haan ji"])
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
    ],
)
def test_asking_to_cancel(message: str) -> None:
    assert asks_to_cancel(message)


@pytest.mark.parametrize(
    "message",
    [
        "yes",
        "where is my order",
        "don't cancel it",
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
