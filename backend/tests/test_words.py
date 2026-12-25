"""The fixed lines in both languages. The English ones must never change by accident."""

import re
from string import Formatter
from types import SimpleNamespace
from typing import Any

import pytest

from app.agent.confirmation import ask_about_needs, ask_to_place, may_say
from app.agent.trace import describe_limits, describe_result
from app.agent.words import (
    ENGLISH,
    ENGLISH_LINES,
    HINGLISH,
    HINGLISH_LINES,
    STATUSES,
)
from app.domain.chat_limits import ChatLimits
from app.domain.consent import asks_something
from app.domain.guardrails import FoodRules, check_dish_for_user, delivery_conflict
from tests.genie_chat import DOSA, LEMON_RICE, Diner, ScriptedModel, add, calls, preview, sit_down
from tests.live_server import LiveServer
from tests.test_confirmation import make_order


def fields(line: str) -> set[str]:
    return {name for _, name, _, _ in Formatter().parse(line) if name}


def test_every_line_has_both_languages_with_the_same_facts() -> None:
    assert HINGLISH_LINES.keys() == ENGLISH_LINES.keys()
    for name, line in ENGLISH_LINES.items():
        assert fields(line) == fields(HINGLISH_LINES[name]), name


def test_no_hinglish_line_was_left_in_english() -> None:
    english = re.compile(
        r"\b(?:the|your|you|it's|isn't|doesn't|nothing|please send|was|of)\b", re.I
    )
    assert [line for line in HINGLISH_LINES.values() if english.search(line)] == []
    assert all(line.isascii() for line in HINGLISH_LINES.values())


@pytest.mark.parametrize("words", [ENGLISH, HINGLISH])
def test_the_questions_leave_no_doubt_that_they_are_questions(words: Any) -> None:
    for line in ("shall_i_order", "order_anyway", "in_english", "misfit_one", "ALLERGEN_CONFLICT"):
        assert words.lines[line].endswith("?")
        assert asks_something(words.lines[line])


def test_checked_and_not_confirmed_never_look_the_same() -> None:
    assert HINGLISH_LINES["none_listed"] == "Menu ke hisaab se nahi hai"
    unsure = [name for name, line in HINGLISH_LINES.items() if "nahi likha" in line]
    assert unsure == ["not_confirmed", "cannot_confirm", "menu_does_not_say"]


def test_the_approved_wording() -> None:
    order = make_order(
        total=2450, requires_ack=("HIGH_VALUE", "OVER_BUDGET"), unverified=("sesame",)
    )
    assert ask_to_place(order, HINGLISH) == (
        "Chaat Corner 45 se 2 Pav Bhaji. Total ₹2,450, Barakhamba Road, Delhi tak lagbhag 22"
        " minute. Yeh aapke ₹400 budget se ₹2,050 zyada hai. Confirm nahi hai: sesame. Menu mein"
        " iske baare mein nahi likha. Order kar doon?"
    )
    assert ask_about_needs(order, order.preview.needs, HINGLISH) == (
        "Yeh order ₹2,450 ka hai, jo ₹2,000 se upar aur aapke ₹400 budget se zyada hai. Isme sesame"
        " hai ya nahi, yeh confirm nahi ho sakta, kyunki menu mein nahi likha. Phir bhi ₹2,450 mein"
        " order kar doon?"
    )
    assert HINGLISH("contains", dish="Lemon Rice", names="peanut") == (
        "Lemon Rice mein peanut hai, jo aapne mana kiya tha."
    )
    assert HINGLISH("fine_with_high_value", total="₹2,450", limit="₹2,000") == (
        "₹2,000 se upar hai, phir bhi ₹2,450 theek hai"
    )
    assert HINGLISH("failed_CHAT_LIMIT") == "Aapne jo kaha tha, usse match nahi karta"


def test_every_reason_the_server_gives_has_a_hinglish_line() -> None:
    def dish(**facts: Any) -> Any:
        basics = {"name": "Fish Fry", "veg_type": "veg", "jain_friendly": False, "allergens": []}
        return SimpleNamespace(**basics | facts)

    conflicts = [
        *check_dish_for_user(dish(allergens=["tree_nut"]), FoodRules("nonveg", ["tree_nut"], [])),
        *check_dish_for_user(dish(), FoodRules("jain", [], ["fish"])),
        *check_dish_for_user(dish(veg_type="egg"), FoodRules("veg", [], [])),
        *check_dish_for_user(dish(veg_type="nonveg"), FoodRules("eggetarian", [], [])),
    ]
    away = delivery_conflict(
        SimpleNamespace(name="Chaat Hub 1", city="Pune"), "Delhi", same_city_only=True
    )
    assert away is not None
    assert [HINGLISH.reason(conflict.reason) for conflict in [*conflicts, away]] == [
        "Isme tree nut hai.",
        "Naam se lagta hai isme fish ho sakta hai.",
        "Isko Jain-friendly nahi likha gaya.",
        "Yeh ande wali dish hai, veg diet mein nahi chalegi.",
        "Yeh non-veg hai, eggetarian diet mein nahi chalegi.",
        "Chaat Hub 1 Pune mein hai, par delivery address Delhi mein. Delhi ka restaurant chuniye,"
        " ya address badliye.",
    ]
    assert ENGLISH.reason("Contains egg.") == "Contains egg."


def test_every_order_status_has_a_hinglish_word() -> None:
    every = {"placed", "accepted", "preparing", "out for delivery", "delivered", "cancelled"}
    assert STATUSES.keys() == every
    on_its_way = {"status": "OUT_FOR_DELIVERY"}
    assert describe_result("track_order", on_its_way, HINGLISH) == "Order: raaste mein hai"
    assert describe_result("track_order", on_its_way) == "Order is out for delivery"


@pytest.mark.parametrize(
    "claim",
    ["Isme peanut nahi hai.", "Peanut bilkul nahi hai isme.", "Peanut ke bina.", "मूंगफली नहीं है"],
)
def test_claude_cannot_deny_an_allergen_in_hinglish_either(claim: str) -> None:
    order = make_order()
    warned = order.preview.model_copy(
        update={"mentioned_allergens": [SimpleNamespace(allergens=["peanut"])]}
    )
    order = order.model_copy(update={"preview": warned})
    assert not may_say(order, claim)
    assert may_say(order, "Bahut teekha hai.")


async def test_a_whole_order_in_hinglish(genie_server: LiveServer, model: ScriptedModel) -> None:
    async with sit_down(genie_server, model, allergens=["egg", "sesame"], budget=300) as diner:
        shown = await diner.say(
            "mujhe kuch teekha chahiye 400 ke andar",
            calls(add(LEMON_RICE), add(DOSA)),
            calls(preview("Bahut teekha.")),
        )

        assert shown.text.startswith(
            "Bahut teekha.\n\nChaat Hub 1 se 1 Lemon Rice (Regular). Total ₹228,"
        )
        assert shown.text.endswith("Order kar doon?")
        ticket = shown.one("preview")
        assert [(stamp["label"], stamp["detail"]) for stamp in ticket["stamps"]] == [
            ("Bina egg", "Menu ke hisaab se nahi hai"),
            ("₹400 ke andar", "₹172 bache"),
            ("Bina sesame", "Menu mein nahi likha. Pehle restaurant se poochhiye."),
        ]
        steps = [step["summary"] for step in shown.all("tool_result")]
        assert steps == [
            "Lemon Rice (Regular) daal di",
            "Limit se upar, isliye kuch nahi badla",
            "Saare check ho gaye. Total ₹228 hai",
        ]

        # The button speaks the chat's language too.
        missing = await diner.press_order(ticket["confirmation_id"])
        assert missing.text.endswith("Phir bhi ₹228 mein order kar doon?")
        placed = await diner.say("haan")
        assert placed.text.startswith("Order ho gaya. Chaat Hub 1 se 1 Lemon Rice (Regular), ₹228,")


async def test_a_dish_that_stopped_fitting_is_explained_in_hinglish(diner: Diner) -> None:
    await diner.say("mujhe lemon rice chahiye", calls(add(LEMON_RICE)), calls(preview()))
    await diner.change_profile(allergens=["peanut"])

    [line] = (await diner.saved_chat())["cart"]["lines"]
    assert line["blocked_reasons"] == ["Isme peanut hai."]


def test_limits_in_a_step() -> None:
    limits = ChatLimits(diet="veg", avoid=["tree_nut"], max_total=300)
    assert describe_limits(limits, HINGLISH) == (
        "Is chat ki limits: veg khana, bina tree nut, ₹300 ke andar"
    )
