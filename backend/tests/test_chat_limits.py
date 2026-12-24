from typing import Any

import pytest

from app.domain.chat_limits import (
    ChatLimits,
    allergens_to_point_out,
    drops_the_limit,
    find_limits,
    named_allergens,
    numbers_in,
)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am"
            " vegetarian",
            {"max_total": 300, "max_eta_minutes": 30, "avoid": ["peanuts"], "diet": "veg"},
        ),
        (
            "a vegetarian dinner without dairy under 350",
            {"max_total": 350, "avoid": ["dairy"]},
        ),
        ("no dairy today", {"avoid": ["dairy"]}),
        ("no nuts or eggs please", {"avoid": ["nuts", "eggs"]}),
        ("I'm allergic to shellfish", {"avoid": ["shellfish"]}),
        ("something gluten free", {"avoid": ["gluten"]}),
        ("kuch teekha 300 ke andar, peanut nahi", {"max_total": 300, "avoid": ["peanut"]}),
        ("under ₹1,200", {"max_total": 1200}),
        ("max 2k", {"max_total": 2000}),
        ("biryani under 300 each", {"max_dish_price": 300}),
        ("thali under rs 250 per plate", {"max_dish_price": 250}),
        ("each dish under 200", {"max_dish_price": 200}),
        ("under 200 each and under 600 total", {"max_dish_price": 200, "max_total": 600}),
        ("not more than 300", {"max_total": 300}),
        ("not under 200 but under 500", {"max_total": 500}),
        ("no peanuts under 300", {"max_total": 300, "avoid": ["peanuts"]}),
        ("nothing fancy, under 300", {"max_total": 300}),
        ("within half an hour", {"max_eta_minutes": 30}),
        ("20 minute mein chahiye", {"max_eta_minutes": 20}),
        ("I'm jain", {"diet": "jain"}),
        ("we are vegetarian but eat eggs", {"diet": "eggetarian"}),
        ("pure veg please", {"diet": "veg"}),
        ("veg only please", {"diet": "veg"}),
        ("main veg hoon", {"diet": "veg"}),
        ("I'm vegetarian, what do you have?", {"diet": "veg"}),
        ("do you have anything without nuts?", {"avoid": ["nuts"]}),
        ("can I get something with no milk?", {"avoid": ["milk"]}),
        ("no peanuts. is there no milk in it?", {"avoid": ["peanuts"]}),
        ("bina doodh", {"avoid": ["doodh"]}),
        ("bina doodh ke kuch do", {"avoid": ["doodh"]}),
        ("doodh nahi", {"avoid": ["doodh"]}),
        ("anda nahi", {"avoid": ["anda"]}),
        ("moongfali nahi", {"avoid": ["moongphali"]}),
        ("doodh nahi.", {"avoid": ["doodh"]}),
        ("peanut nahi, rice do", {"avoid": ["peanut"]}),
        ("nahi, peanut nahi chahiye", {"avoid": ["peanut"]}),
        ("nuts nahi. under 300", {"avoid": ["nuts"], "max_total": 300}),
        ("mujhe peanut se allergy hai", {"avoid": ["peanut"]}),
        ("doodh aur peanut se allergy hai", {"avoid": ["doodh", "peanut"]}),
        ("paneer se allergy hai", {"avoid": ["paneer"]}),
        ("I'm allergic to cheese and nuts, show me rice", {"avoid": ["nuts", "cheese"]}),
        ("have a peanut allergy", {"avoid": ["peanut"]}),
        ("what's good for my nut allergy?", {"avoid": ["nut"]}),
        ("no peanuts allergy hai", {"avoid": ["peanuts"]}),
        ("have to avoid dairy", {"avoid": ["dairy"]}),
        ("is baar no dairy", {"avoid": ["dairy"]}),
        ("has to be veg only", {"diet": "veg"}),
        ("is baar veg only", {"diet": "veg"}),
        ("not spicy veg only", {"diet": "veg"}),
        ("main veg hoon peanut nahi", {"diet": "veg", "avoid": ["peanut"]}),
        ("do you have a biryani without nuts?", {"avoid": ["nuts"]}),
        ("can i have a dosa with no dairy?", {"avoid": ["dairy"]}),
        ("is there a dosa with no nuts?", {"avoid": ["nuts"]}),
        ("i want a biryani, no nuts?", {"avoid": ["nuts"]}),
        ("ande nahi chahiye", {"avoid": ["ande"]}),
        ("no walnuts", {"avoid": ["walnuts"]}),
        ("pista nahi", {"avoid": ["pista"]}),
        ("kaju mat daalna", {"avoid": ["kaju"]}),
        ("doodh aur anda nahi", {"avoid": ["doodh", "anda"]}),
        ("kya bina peanut kuch milega?", {"avoid": ["peanut"]}),
        ("do plate biryani bina peanut", {"avoid": ["peanut"]}),
        ("no nuts, eggs or dairy", {"avoid": ["nuts", "eggs", "dairy"]}),
    ],
)
def test_limits_are_read_from_common_wording(message: str, expected: dict[str, Any]) -> None:
    assert find_limits(message).model_dump(exclude_defaults=True) == expected


@pytest.mark.parametrize(
    "message",
    [
        "chicken biryani for two",
        "make it two",
        "swap the paneer for something less spicy",
        "no, peanuts are fine",
        "no, peanuts please",
        "nahi, peanut theek hai",
        "mujhe nut allergy nahi hai",
        "I don't have a nut allergy",
        "no peanut allergy",
        "does this trigger a nut allergy?",
        "i want a dosa, is there no milk in it?",
        "i want this one, no milk in it?",
        "anda chahiye, doodh nahi hai kya",
        "is there no milk?",
        "do you have no milk?",
        "no egg biryani, just chicken",
        "no paneer this time",
        "no problem",
        "I'm not allergic to peanuts any more",
        "I don't mind eggs",
        "I'm not vegetarian",
        "non veg only",
        "non-veg only please",
        "I'm strictly non-veg",
        "not veg only",
        "main veg nahi hoon",
        "hum veg nahi hain",
        "is this veg only?",
        "what jain food do you have",
        "is this veg only",
        "are you pure veg?",
        "is there no milk in it?",
        "is there no milk in it",
        "no milk in it?",
        "can you check there's no milk in it?",
        "does it have no egg?",
        "egg nahi hai kya",
        "isme doodh nahi hai kya",
        "sirf anda nahi, chicken bhi",
        "paneer nahi",
        "egg nahi hai kya?",
        "isme peanut nahi hai?",
        "above 300",
        "no less than 300",
        "not under 350",
        "nothing under 200",
        "nothing less than 200",
        "I don't want anything under 200",
        "200 ke andar nahi",
        "not in 20 minutes",
        "nothing within an hour",
        "under 5 spice",
        "at most 10 pieces",
        "under 300 per person",
        "something nice",
    ],
)
def test_other_messages_set_nothing(message: str) -> None:
    assert find_limits(message) == ChatLimits()


def test_food_rules_only_get_stricter() -> None:
    limits = ChatLimits().tighten(diet="veg", avoid=["dairy"])

    assert limits.tighten(diet="nonveg") == limits
    assert limits.tighten(diet="jain").diet == "jain"
    assert limits.tighten(avoid=[]).avoid == ["dairy"]
    assert limits.tighten(avoid=["peanuts", "kiwi"]).avoid == ["dairy", "peanut", "kiwi"]
    assert limits.merge(ChatLimits(diet="eggetarian")).diet == "veg"


@pytest.mark.parametrize(
    ("message", "allergen"),
    [("bina doodh", "dairy"), ("anda nahi", "egg"), ("moongfali nahi", "peanut")],
)
def test_hinglish_words_reach_the_menus_own_allergens(message: str, allergen: str) -> None:
    assert ChatLimits().merge(find_limits(message)).food_rules.allergens == [allergen]


NEWER_WORDS = {
    "egg": ["ande", "anday"],
    "tree_nut": [
        *("walnut", "akhrot", "pista", "pistachio", "hazelnut", "pecan", "macadamia"),
        *("walnuts", "pistachios", "hazelnuts", "pecans"),
    ],
    "shellfish": [
        *("lobster", "squid", "oyster", "mussel", "clam", "scallop"),
        *("oysters", "mussels", "clams", "scallops"),
    ],
}


@pytest.mark.parametrize(
    ("allergen", "word"),
    [(allergen, word) for allergen, words in NEWER_WORDS.items() for word in words],
)
def test_every_allergen_word_sets_a_limit_and_is_noticed(allergen: str, word: str) -> None:
    for message in (f"no {word}", f"{word} nahi", f"{word} se allergy hai"):
        assert ChatLimits().merge(find_limits(message)).food_rules.allergens == [allergen]
    assert named_allergens([f"does it have {word}?"]) == {allergen}
    assert find_limits(f"does it have {word}?") == ChatLimits()


def test_the_latest_number_replaces_the_old_one() -> None:
    limits = ChatLimits(max_total=300, max_eta_minutes=30)

    changed = limits.merge(find_limits("ok make it under 500"))

    assert (changed.max_total, changed.max_eta_minutes) == (500, 30)


def test_food_rules_cover_diet_and_custom_words() -> None:
    rules = ChatLimits(diet="jain", avoid=["milk", "kiwi"]).food_rules

    assert (rules.diet, rules.allergens, rules.custom_allergens) == ("jain", ["dairy"], ["kiwi"])
    assert ChatLimits().food_rules.diet == "nonveg"


def test_numbers_in_a_message() -> None:
    assert numbers_in("raise it to ₹1,500 and 2 hours") == {1500, 2, 120}
    assert numbers_in("2.5k is fine") == {2500}
    assert numbers_in("half an hour") == {30}
    assert numbers_in("an hour") == {60}
    assert numbers_in("a bit more") == set()


def test_dropping_a_limit_takes_plain_words() -> None:
    assert drops_the_limit("forget the budget")
    assert drops_the_limit("price doesn't matter")
    assert drops_the_limit("I'm not in a hurry")
    assert not drops_the_limit("show me more")


@pytest.mark.parametrize(
    ("message", "named"),
    [
        ("peanut chikki please", {"peanut"}),
        ("is there no milk in it?", {"dairy"}),
        ("my kid can't have nuts", {"peanut", "tree_nut"}),
        ("moongfali se problem hoti hai", {"peanut"}),
        ("is it eggless", {"egg"}),
        ("no paneer this time", set()),
        ("paneer butter masala please", set()),
        ("make it two", set()),
    ],
)
def test_naming_an_allergen_counts_however_it_is_said(message: str, named: set[str]) -> None:
    assert named_allergens(["hello", message]) == named


@pytest.mark.parametrize(
    ("dish", "messages", "pointed_out"),
    [
        ("Egg Fried Rice (Large)", ["egg fried rice"], set()),
        ("Egg Fried Rice", ["Two Egg  Fried Rices please", "make it three"], set()),
        ("Peanut Chikki", ["kuch meetha", "peanut chikki chahiye"], set()),
        ("Prawn Curry", ["get me a prawn curry"], set()),
        ("Egg Fried Rice", ["two egg fried rices please"], set()),
        ("Egg Fried Rice", ["Hi, I'd like 2 large egg fried rice."], set()),
        ("Egg Fried Rice", ["mujhe ek egg fried rice chahiye"], set()),
        # The name gives it away, but the user also spoke about the allergen itself.
        ("Egg Fried Rice", ["egg fried rice", "does it have egg?"], {"egg"}),
        ("Peanut Chikki", ["peanuts make my kid ill", "peanut chikki please"], {"peanut"}),
        ("Peanut Chikki", ["my son can't have peanut chikki"], {"peanut"}),
        ("Peanut Chikki", ["anything but peanut chikki"], {"peanut"}),
        ("Peanut Chikki", ["peanut chikki gives my daughter a rash"], {"peanut"}),
        ("Egg Fried Rice", ["egg fried rice gives me hives"], {"egg"}),
        ("Egg Fried Rice", ["skip the egg fried rice"], {"egg"}),
        ("Egg Fried Rice", ["anything other than egg fried rice"], {"egg"}),
        ("Egg Fried Rice", ["egg fried rice se khujli hoti hai"], {"egg"}),
        ("Egg Fried Rice", ["egg fried rice 🤢"], {"egg"}),
        # A plain order doesn't undo what was said before it.
        ("Egg Fried Rice", ["egg fried rice gives me hives", "egg fried rice please"], {"egg"}),
        ("Peanut Chikki", ["is peanut chikki safe for my son"], {"peanut"}),
        # Another dish than the one asked for, or a name that doesn't say it.
        ("Egg Biryani", ["egg fried rice"], {"egg"}),
        ("Lemon Rice", ["i react badly to peanuts", "lemon rice"], {"peanut"}),
        ("Lemon Rice", ["peanut rice please"], {"peanut"}),
        ("Masala Dosa", ["a masala dosa"], set()),
        # Asking for one dish says nothing about the allergens of another.
        ("Lemon Rice", ["peanut chikki and lemon rice"], {"peanut"}),
    ],
)
def test_asking_for_a_dish_by_name_needs_no_warning(
    dish: str, messages: list[str], pointed_out: set[str]
) -> None:
    assert allergens_to_point_out(dish, messages) == pointed_out


@pytest.mark.parametrize(
    "message",
    [
        *("veg khana dikhao", "jain khana chahiye", "veg food do", "anda na ho to bhi chalega"),
        *("anda na ho to chalega", "anda ke bina bhi chalega"),
    ],
)
def test_a_kind_of_food_is_no_diet_and_doing_without_is_no_allergy(message: str) -> None:
    assert find_limits(message) == ChatLimits()


@pytest.mark.parametrize(
    "message", ["anda nahi", "anda na ho", "anda na ho to hi dena", "anda ke bina"]
)
def test_a_real_no_next_to_them_still_counts(message: str) -> None:
    assert ChatLimits().merge(find_limits(message)).food_rules.allergens == ["egg"]
