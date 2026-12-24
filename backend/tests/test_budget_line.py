"""The line that says how far a ticket is over the user's budget. Code writes it, not the model."""

import pytest

from tests.genie_chat import (
    DOSA,
    IDLI,
    Diner,
    ScriptedModel,
    add,
    calls,
    order_dosa,
    preview,
    says,
    sit_down,
)
from tests.live_server import LiveServer

# The dosa is ₹343, the idli ₹286, and the budget ₹500 unless a test says otherwise.
SECOND_QUESTION = "This order is ₹629, which is over your ₹500 budget. Place it for ₹629 anyway?"


async def test_over_and_back_under_after_removing_a_dish(diner: Diner) -> None:
    over = await diner.say("a dosa and an idli", calls(add(), add(IDLI)), calls(preview("Both.")))
    assert "This is ₹129 over your ₹500 budget. Shall I place the order?" in over.text

    remove = ("update_cart_item", {"dish_id": IDLI, "quantity": 0})
    under = await diner.say(
        "drop the idli", calls(remove), calls(preview("Just the dosa, within your ₹500 budget."))
    )

    assert "over your" not in under.text
    # Within the budget, the model may say so itself.
    assert "Just the dosa, within your ₹500 budget." in under.text
    assert (await diner.say("yes")).ending == "ordered"


async def test_the_amount_follows_the_cart(diner: Diner) -> None:
    assert "budget" not in (await order_dosa(diner)).text
    for quantity, excess in ((2, "₹186"), (3, "₹529")):
        change = ("update_cart_item", {"dish_id": DOSA, "quantity": quantity})
        shown = await diner.say("one more", calls(change), calls(preview("Done.")))
        assert shown.text.count("budget") == 1
        assert f"This is {excess} over your ₹500 budget." in shown.text


@pytest.mark.parametrize(("budget", "excess"), [(344, None), (343, None), (342, "₹1")])
async def test_exactly_on_budget_is_not_over_it(
    genie_server: LiveServer, model: ScriptedModel, budget: int, excess: str | None
) -> None:
    async with sit_down(genie_server, model, budget=budget) as diner:
        shown = await order_dosa(diner)

        assert ("budget" in shown.text) == (excess is not None)
        assert excess is None or f"This is {excess} over your ₹342 budget." in shown.text
        yes = await diner.say("yes")
        assert yes.ending == ("ordered" if excess is None else "awaiting_yes")


async def test_the_second_question_is_unchanged(diner: Diner) -> None:
    await diner.say("a dosa and an idli", calls(add(), add(IDLI)), calls(preview("Both.")))

    assert (await diner.say("yes")).text == SECOND_QUESTION
    assert (await diner.say("yes")).ending == "ordered"


@pytest.mark.parametrize(
    ("asked", "claude", "kept", "ours"),
    [
        (
            "two dosas",
            "Two dosas. Heads up, this goes over your usual ₹500 budget.",
            "Two dosas.\n\n2 Mysore Masala Dosa from",
            "This is ₹186 over your ₹500 budget. Shall I place the order?",
        ),
        (
            "do dosa chahiye",
            "Do dosa add kiye hain. Yeh aapke ₹500 budget se zyada hai.",
            "Do dosa add kiye hain.\n\nChaat Hub 1 se 2 Mysore Masala Dosa.",
            "Yeh aapke ₹500 budget se ₹186 zyada hai. Order kar doon?",
        ),
    ],
    ids=["english", "hinglish"],
)
async def test_it_is_said_once_even_if_claude_says_it_too(
    diner: Diner, asked: str, claude: str, kept: str, ours: str
) -> None:
    shown = await diner.say(asked, calls(add(quantity=2)), calls(preview(claude)))

    assert shown.text.startswith(kept)
    assert shown.text.count("budget") == 1
    assert shown.text.endswith(ours)


async def test_it_is_still_there_after_a_reload(diner: Diner) -> None:
    shown = await order_dosa(diner, quantity=2)

    saved = await diner.saved_chat()

    assert saved["messages"][-1]["text"] == shown.text
    assert "This is ₹186 over your ₹500 budget." in saved["messages"][-1]["text"]
    assert saved["preview"] is not None


async def test_a_ticket_without_the_model_has_it_too(diner: Diner) -> None:
    """A dish taken out on the website, then a fresh ticket from its button."""
    await diner.say("a dosa and an idli", calls(add(), add(IDLI)), calls(preview("Both.")))
    assert "This is ₹129 over your ₹500 budget." in (await diner.renew_ticket()).text

    await diner.http.put(f"/api/cart/items/{IDLI}", json={"quantity": 0})

    assert "budget" not in (await diner.renew_ticket()).text


async def test_a_lower_budget_shows_up_on_the_next_ticket(diner: Diner) -> None:
    assert "budget" not in (await order_dosa(diner)).text
    await diner.change_profile(budget=300)

    assert "This is ₹43 over your ₹300 budget." in (await diner.say("yes")).text


async def test_no_ticket_means_no_line(diner: Diner) -> None:
    answer = await diner.say("two dosas", calls(add(quantity=2)), says("Added two. Anything else?"))

    assert "budget" not in answer.text
