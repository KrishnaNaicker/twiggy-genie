from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.agent.confirmation import (
    PendingOrder,
    ask_about_needs,
    ask_to_place,
    build_pending_order,
    confirm_placed,
)
from app.domain.chat_limits import ChatLimits

NOW = datetime(2026, 12, 23, 12, tzinfo=UTC)


def make_order(
    *,
    total: int = 272,
    requires_ack: tuple[str, ...] = (),
    unverified: tuple[str, ...] = (),
    limits: ChatLimits | None = None,
    **profile: Any,
) -> PendingOrder:
    line = {
        "dish_id": "D0001",
        "name": "Pav Bhaji",
        "quantity": 2,
        "unit_price": total // 2,
        "line_total": total,
        "safe_for_you": True,
        "blocked_reasons": [],
        "veg_type": "veg",
        "spice_level": 4,
        "allergens": ["gluten"],
    }
    cart = {
        "restaurant_id": "R001",
        "restaurant_name": "Chaat Corner 45",
        "lines": [line],
        "subtotal": total,
        "total": total,
        "eta_minutes": 22,
        "restaurant_rating": 4.4,
    }
    preview = {
        "confirmation_id": "cnf_1",
        "expires_at": NOW + timedelta(minutes=5),
        "delivery_address": "Barakhamba Road, Delhi",
        "total": total,
        "requires_ack": list(requires_ack),
        "unverified_allergens": list(unverified),
    }
    someone = {"diet": "nonveg", "allergens": [], "budget": 400} | profile
    return build_pending_order(preview, cart, someone, limits or ChatLimits())


def test_the_first_question_names_everything_that_matters() -> None:
    assert ask_to_place(make_order(unverified=("sesame",))) == (
        "2 Pav Bhaji from Chaat Corner 45. That's ₹272, about 22 minutes to Barakhamba Road, Delhi."
        " Not confirmed: sesame. The menu doesn't say. Shall I place the order?"
    )


@pytest.mark.parametrize(
    ("order", "question"),
    [
        (
            make_order(total=2450, requires_ack=("HIGH_VALUE", "OVER_BUDGET")),
            "This order is ₹2,450, which is above ₹2,000 and over your ₹400 budget. Place it for"
            " ₹2,450 anyway?",
        ),
        (
            make_order(unverified=("sesame", "kiwi")),
            "I can't confirm it's free of sesame or kiwi, because the menu doesn't say. Place it"
            " for ₹272 anyway?",
        ),
        (
            make_order(total=2450, requires_ack=("HIGH_VALUE",), unverified=("sesame",)),
            "This order is ₹2,450, which is above ₹2,000. I can't confirm it's free of sesame,"
            " because the menu doesn't say. Place it for ₹2,450 anyway?",
        ),
    ],
)
def test_the_second_question_names_everything_still_open(
    order: PendingOrder, question: str
) -> None:
    assert ask_about_needs(order, order.open_needs(accepted=())) == question


def test_the_website_gets_one_box_per_need() -> None:
    order = make_order(
        total=2450, requires_ack=("HIGH_VALUE", "OVER_BUDGET"), unverified=("sesame", "kiwi")
    )

    assert [(need.id, need.text) for need in order.preview.needs] == [
        ("HIGH_VALUE", "I'm fine with ₹2,450, which is above ₹2,000"),
        ("OVER_BUDGET", "I'm fine with ₹2,450, which is over my ₹400 budget"),
        ("UNVERIFIED_ALLERGENS", "I understand sesame and kiwi aren't confirmed"),
    ]
    assert [need.id for need in order.open_needs({"HIGH_VALUE", "UNVERIFIED_ALLERGENS"})] == [
        "OVER_BUDGET"
    ]
    assert order.acknowledge == ["HIGH_VALUE", "OVER_BUDGET"]


def test_stamps_cover_what_was_asked_and_never_fake_a_tick() -> None:
    order = make_order(
        unverified=("sesame",),
        limits=ChatLimits(diet="veg", avoid=["dairy", "sesame"], max_total=300, max_eta_minutes=30),
        diet="eggetarian",
        allergens=["peanut", "tree_nut"],
    )

    stamps = [(stamp.label, stamp.confirmed, stamp.detail) for stamp in order.preview.stamps]
    assert stamps == [
        ("Veg", True, "Every dish"),
        ("No dairy", True, "None listed"),
        ("No peanuts", True, "None listed"),
        ("No tree nuts", True, "None listed"),
        ("Under ₹300", True, "₹28 to spare"),
        ("30 min", True, "8 min to spare"),
        ("No sesame", False, "This menu doesn't say. Ask the restaurant first."),
    ]


def test_ok_only_counts_straight_after_the_question() -> None:
    order = make_order()
    assert order.accepts("ok")

    order.reset()

    assert not order.accepts("ok")
    assert order.accepts("place the order")


def test_a_preview_expires_at_its_time() -> None:
    order = make_order()

    assert not order.expired(NOW + timedelta(seconds=299))
    assert order.expired(NOW + timedelta(seconds=300))


def test_the_receipt_names_the_order() -> None:
    placed = {
        "order_id": "ORD-1",
        "total": 272,
        "eta_minutes": 22,
        "delivery_address": "Barakhamba Road, Delhi",
    }

    assert confirm_placed(placed, make_order().preview.cart) == (
        "Order placed. 2 Pav Bhaji from Chaat Corner 45, ₹272, about 22 minutes to Barakhamba"
        " Road, Delhi. Your order id is ORD-1. You can cancel until the kitchen starts cooking."
    )


@pytest.mark.parametrize(
    ("total", "budget", "line"),
    [
        (620, 500, " This is ₹120 over your ₹500 budget."),
        (502, 500, " This is ₹2 over your ₹500 budget."),
        (2720, 1500, " This is ₹1,220 over your ₹1,500 budget."),
        (500, 500, ""),
        (272, 500, ""),
    ],
)
def test_the_ticket_says_how_far_over_budget_it_is(total: int, budget: int, line: str) -> None:
    asked = ask_to_place(make_order(total=total, budget=budget))

    assert f"minutes to Barakhamba Road, Delhi.{line} Shall I place the order?" in asked
    assert asked.count("budget") == (1 if line else 0)
