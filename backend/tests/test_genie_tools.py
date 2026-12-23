"""What the model is shown, checked against the real menus."""

import json
from typing import Any

from app.agent.prompt import PROMPT
from tests.genie_chat import RESTAURANT, Diner, ScriptedModel, calls, says, sit_down
from tests.live_server import LiveServer


def last_result(model: ScriptedModel) -> dict[str, Any]:
    result: dict[str, Any] = json.loads(model.requests[-1].messages[-1]["content"][0]["content"])
    return result


async def test_every_rating_says_whose_it_is(diner: Diner) -> None:
    await diner.say("dosa", calls(("search_restaurants", {"query": "dosa"})), says("Here."))
    [match, *_] = last_result(diner.model)["results"]
    assert "rating" not in match and "restaurant_rating" in match
    assert all("rating" not in dish and "dish_rating" in dish for dish in match["top_matches"])

    await diner.say("menu", calls(("get_menu", {"restaurant_id": RESTAURANT})), says("Here."))
    dishes = last_result(diner.model)["dishes"]
    assert all("rating" not in dish and "dish_rating" in dish for dish in dishes)


async def test_the_ticket_still_shows_the_restaurants_rating(diner: Diner) -> None:
    answer = await diner.say(
        "a dosa",
        calls(("search_restaurants", {"query": "Mysore Masala Dosa"})),
        calls(("add_to_cart", {"dish_id": "D0001", "restaurant_id": RESTAURANT})),
        says("Added."),
    )

    assert answer.one("cart")["cart"]["restaurant_rating"] == 4.7


async def test_a_missing_paneer_biryani_turns_up_other_paneer_dishes(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    """Pune has no biryani at all, so the first search already has to hold the closest dishes."""
    async with sit_down(genie_server, model, diet="veg", city="Pune") as diner:
        search = ("search_restaurants", {"query": "paneer biryani"})
        await diner.say("paneer biryani", calls(search), says("Here."))

    found = last_result(model)
    names = [dish["name"] for match in found["results"] for dish in match["top_matches"]]
    assert not found["exact_match"]
    assert names and all("Paneer" in name for name in names)


def test_the_prompt_covers_ratings_and_the_closest_dish() -> None:
    assert "say whose it is" in PROMPT
    assert "same main ingredient first" in PROMPT
