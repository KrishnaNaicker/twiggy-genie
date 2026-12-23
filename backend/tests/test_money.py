import pytest

from app.agent.confirmation import ask_about_needs, ask_to_place
from app.agent.trace import describe_result
from app.domain.chat_limits import numbers_in
from app.domain.money import rupees
from tests.test_confirmation import make_order


@pytest.mark.parametrize(
    ("amount", "written"),
    [
        (0, "₹0"),
        (272, "₹272"),
        (2720, "₹2,720"),
        (27_200, "₹27,200"),
        (100_000, "₹1,00,000"),
        (12_345_678, "₹1,23,45,678"),
        (-1500, "-₹1,500"),
    ],
)
def test_prices_are_written_the_indian_way(amount: int, written: str) -> None:
    assert rupees(amount) == written
    # Code reads its own prices back to see which limit a question was about.
    assert abs(amount) in numbers_in(written)


def test_genies_own_messages_use_it() -> None:
    order = make_order(total=2720, requires_ack=("HIGH_VALUE", "OVER_BUDGET"), budget=1500)
    assert "That's ₹2,720," in ask_to_place(order)
    assert ask_about_needs(order, order.preview.needs) == (
        "This order is ₹2,720, which is above ₹2,000 and over your ₹1,500 budget. Place it for"
        " ₹2,720 anyway?"
    )
    assert [need.text for need in order.preview.needs] == [
        "I'm fine with ₹2,720, which is above ₹2,000",
        "I'm fine with ₹2,720, which is over my ₹1,500 budget",
    ]
    assert describe_result("preview_order", {"total": 2720}).endswith("₹2,720")
