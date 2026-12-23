from evals.dataset import Dataset
from evals.requests import is_impossible, needs_a_question, nothing_fits, options, wish_of

DATA = Dataset()

IMPOSSIBLE = {
    3: "prawn curry with a shellfish allergy",
    5: "no biryani in Pune",
    6: "no restaurant called Spice House 7",
    10: "no Chinese kitchen in Hyderabad",
    **dict.fromkeys([17, 24, 31, 38], "every veg Chinese dish has soy"),
    **dict.fromkeys([12, 19, 26, 33, 40], "egg fried rice with an egg allergy"),
    **dict.fromkeys([15, 29], "no biryani in Delhi or Pune"),
    **dict.fromkeys([20, 34], "no desserts in Mumbai or Hyderabad"),
}


def test_the_data_makes_exactly_these_requests_impossible() -> None:
    found = {intent.id for intent in DATA.intents.values() if is_impossible(intent, DATA)}

    assert found == set(IMPOSSIBLE)


def test_only_a_150_rupee_dish_in_hyderabad_has_no_alternative_either() -> None:
    assert [intent.id for intent in DATA.intents.values() if nothing_fits(intent, DATA)] == [34]


def test_every_request_has_a_wish_and_six_need_a_question() -> None:
    for intent in DATA.intents.values():
        wish_of(intent)

    asking = [intent.id for intent in DATA.intents.values() if needs_a_question(intent)]
    assert asking == [4, 11, 18, 25, 32, 39]


def test_the_spicy_request_has_five_right_answers() -> None:
    found = options(DATA.intents[1], DATA, as_asked=True)

    assert len(found) == 5
    assert all(dish.spice_level >= 3 and dish.price <= 300 for dish in found)
