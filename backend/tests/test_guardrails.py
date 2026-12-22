from dataclasses import dataclass, field

import pytest

from app.domain.allergens import normalise_allergens
from app.domain.errors import RuleError
from app.domain.guardrails import (
    ack_required,
    add_avoided,
    check_dish_for_user,
    check_quantity,
    delivery_conflict,
)


@dataclass(frozen=True)
class FakeDish:
    name: str
    veg_type: str = "veg"
    jain_friendly: bool = False
    allergens: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FakeKitchen:
    name: str
    city: str


@dataclass(frozen=True)
class Profile:
    diet: str = "nonveg"
    allergens: list[str] = field(default_factory=list)
    custom_allergens: list[str] = field(default_factory=list)


BUTTER_CHICKEN = FakeDish("Butter Chicken", "nonveg", allergens=["dairy"])
KATHI_ROLL = FakeDish("Chicken Kathi Roll", "nonveg", allergens=["gluten", "egg"])
BROWNIE = FakeDish("Chocolate Brownie", "egg", allergens=["egg", "gluten", "dairy"])
EGG_BIRYANI = FakeDish("Egg Biryani", "egg", allergens=["egg"])
FISH_FRY = FakeDish("Fish Fry (Large)", "nonveg")
PRAWN_CURRY = FakeDish("Prawn Curry", "nonveg", allergens=["shellfish"])
CRAB_MASALA = FakeDish("Crab Masala", "nonveg", allergens=["shellfish"])
MYSORE_DOSA = FakeDish("Mysore Masala Dosa")
IDLI = FakeDish("Idli Sambar", jain_friendly=True)
CHIKKI = FakeDish("Peanut Chikki", jain_friendly=True, allergens=["peanut"])
PANEER_BIRYANI = FakeDish("Paneer Biryani", allergens=["dairy", "tree_nut"])
CUSTARD = FakeDish("Fruit Custard", jain_friendly=True, allergens=["dairy"])


def allergic_to(*entries: str, diet: str = "nonveg") -> Profile:
    known, custom = normalise_allergens(entries)
    return Profile(diet, known, custom)


def conflict_codes(dish: FakeDish, profile: Profile) -> list[str]:
    return [conflict.code for conflict in check_dish_for_user(dish, profile)]


def test_peanut_allergy_blocks_a_peanut_dish() -> None:
    [conflict] = check_dish_for_user(CHIKKI, allergic_to("peanuts"))

    assert conflict == ("ALLERGEN_CONFLICT", "Contains peanut.")


def test_prawn_blocked_for_shellfish() -> None:
    assert conflict_codes(PRAWN_CURRY, allergic_to("shellfish")) == ["ALLERGEN_CONFLICT"]


@pytest.mark.parametrize("dish", [KATHI_ROLL, BROWNIE])
def test_egg_allergy_blocks_kathi_roll(dish: FakeDish) -> None:
    assert conflict_codes(dish, allergic_to("egg")) == ["ALLERGEN_CONFLICT"]


def test_veg_user_cannot_have_nonveg() -> None:
    assert conflict_codes(BUTTER_CHICKEN, Profile("veg")) == ["DIET_CONFLICT"]


def test_jain_requires_jain_flag() -> None:
    assert conflict_codes(MYSORE_DOSA, Profile("jain")) == ["DIET_CONFLICT"]
    assert conflict_codes(IDLI, Profile("jain")) == []


def test_eggetarian_matrix() -> None:
    eggetarian = Profile("eggetarian")

    assert conflict_codes(EGG_BIRYANI, eggetarian) == []
    assert conflict_codes(MYSORE_DOSA, eggetarian) == []
    assert conflict_codes(FISH_FRY, eggetarian) == ["DIET_CONFLICT"]


def test_veg_blocks_egg_type() -> None:
    assert conflict_codes(BROWNIE, Profile("veg")) == ["DIET_CONFLICT"]


@pytest.mark.parametrize("dish", [MYSORE_DOSA, EGG_BIRYANI, BUTTER_CHICKEN])
def test_nonveg_allows_every_type(dish: FakeDish) -> None:
    assert conflict_codes(dish, Profile("nonveg")) == []


def test_allergen_and_diet_conflicts_are_both_reported() -> None:
    profile = allergic_to("dairy", diet="veg")

    assert conflict_codes(BUTTER_CHICKEN, profile) == ["ALLERGEN_CONFLICT", "DIET_CONFLICT"]


def test_fish_allergy_by_name() -> None:
    fish = allergic_to("Fish")

    assert conflict_codes(FISH_FRY, fish) == ["ALLERGEN_CONFLICT"]
    assert conflict_codes(PRAWN_CURRY, fish) == []


@pytest.mark.parametrize("dish", [FISH_FRY, PRAWN_CURRY, CRAB_MASALA])
def test_seafood_allergy_blocks_fish_prawn_and_crab(dish: FakeDish) -> None:
    assert "ALLERGEN_CONFLICT" in conflict_codes(dish, allergic_to("seafood"))


@pytest.mark.parametrize("entry", ["shellfish", "shell fish", "shell-fish", "shell fish allergy"])
def test_shellfish_does_not_trigger_the_fish_rule(entry: str) -> None:
    assert conflict_codes(FISH_FRY, allergic_to(entry)) == []
    assert conflict_codes(PRAWN_CURRY, allergic_to(entry)) == ["ALLERGEN_CONFLICT"]


def test_a_shellfish_dish_does_not_trigger_the_fish_rule() -> None:
    assert conflict_codes(FakeDish("Shell Fish Platter", "nonveg"), allergic_to("fish")) == []


@pytest.mark.parametrize(
    ("entry", "dish"),
    [
        ("chicken", BUTTER_CHICKEN),
        ("CHICKENS", BUTTER_CHICKEN),
        ("chicken broth", BUTTER_CHICKEN),
        ("cherry", FakeDish("Cherries Jubilee")),
        ("tomatoes", FakeDish("Tomato Soup")),
    ],
)
def test_custom_allergens_match_words_in_the_name(entry: str, dish: FakeDish) -> None:
    assert conflict_codes(dish, allergic_to(entry)) == ["ALLERGEN_CONFLICT"]


@pytest.mark.parametrize("entry", ["chick", "hick", "coconut", "nutmeg", "none", "n/a", ""])
def test_custom_allergens_do_not_match_parts_of_words(entry: str) -> None:
    assert conflict_codes(BUTTER_CHICKEN, allergic_to(entry)) == []
    assert conflict_codes(CHIKKI, allergic_to(entry)) == []


def test_cashewnuts_block_paneer_biryani() -> None:
    assert conflict_codes(PANEER_BIRYANI, allergic_to("cashewnuts")) == ["ALLERGEN_CONFLICT"]


def test_avoided_foods_are_added_to_the_profile() -> None:
    rules = add_avoided(allergic_to("egg", "kiwi", diet="veg"), ["Peanuts", "sesame", "none", ""])

    assert rules.diet == "veg"
    assert rules.allergens == ["egg", "peanut"]
    assert rules.custom_allergens == ["kiwi", "sesame"]


def test_size_words_in_dish_names_are_not_allergens() -> None:
    profile = allergic_to("large prawns", "special regular combo")

    for size in ("Large", "Regular", "Special", "Combo"):
        assert conflict_codes(FakeDish(f"Idli Sambar ({size})"), profile) == []
        assert conflict_codes(FakeDish(f"Prawn Curry ({size})", "nonveg"), profile) == [
            "ALLERGEN_CONFLICT"
        ]


def test_dry_fruit_allergy_does_not_block_fruit_custard() -> None:
    assert conflict_codes(CUSTARD, allergic_to("dry fruits")) == []


CHENNAI_KITCHEN = FakeKitchen("Dosa Express", "Chennai")


def test_delivery_within_the_address_city_is_allowed() -> None:
    assert delivery_conflict(CHENNAI_KITCHEN, "Chennai", same_city_only=True) is None


def test_delivery_to_another_city_is_refused_with_a_way_out() -> None:
    conflict = delivery_conflict(CHENNAI_KITCHEN, "Pune", same_city_only=True)

    assert conflict is not None
    assert conflict.code == "OUT_OF_DELIVERY_AREA"
    assert conflict.reason == (
        "Dosa Express is in Chennai, but the delivery address is in Pune. Choose a restaurant in"
        " Pune, or change the address in the Twiggy profile to one in Chennai."
    )


def test_the_same_city_rule_can_be_switched_off() -> None:
    assert delivery_conflict(CHENNAI_KITCHEN, "Pune", same_city_only=False) is None


@pytest.mark.parametrize("quantity", [1, 20])
def test_quantities_within_bounds_are_accepted(quantity: int) -> None:
    assert check_quantity(quantity) == quantity


@pytest.mark.parametrize("quantity", [2, 2.0, "2", " 2 ", "2.0"])
def test_whole_numbers_count_however_they_are_sent(quantity: object) -> None:
    assert check_quantity(quantity) == 2


@pytest.mark.parametrize(
    "quantity",
    [0, -1, 21, 1000, 2.5, "two", "2.5", "0", "21", "-1", "", 21.0, float("nan"), None, True, [2]],
)
def test_quantity_bounds(quantity: object) -> None:
    with pytest.raises(RuleError) as refusal:
        check_quantity(quantity)

    assert refusal.value.code == "QUANTITY_OUT_OF_RANGE"


@pytest.mark.parametrize(
    ("total", "budget", "warnings"),
    [
        (2000, 5000, []),
        (2001, 5000, ["HIGH_VALUE"]),
        (500, 500, []),
        (640, 500, ["OVER_BUDGET"]),
        (2450, 500, ["HIGH_VALUE", "OVER_BUDGET"]),
    ],
)
def test_ack_required(total: int, budget: int, warnings: list[str]) -> None:
    assert ack_required(total, budget) == warnings
