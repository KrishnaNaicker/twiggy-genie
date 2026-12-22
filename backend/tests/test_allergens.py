import pytest

from app.domain.allergens import normalise_allergens


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ("peanuts", ["peanut"]),
        ("Peanut", ["peanut"]),
        ("nuts", ["peanut", "tree_nut"]),
        ("milk", ["dairy"]),
        ("wheat", ["gluten"]),
        ("prawns", ["shellfish"]),
        ("eggs", ["egg"]),
        ("soya", ["soy"]),
        ("tree_nut", ["tree_nut"]),
        ("Tree Nuts", ["tree_nut"]),
        ("tree-nut", ["tree_nut"]),
        ("cashews", ["tree_nut"]),
        ("  Paneer ", ["dairy"]),
        ("peanuts, eggs", ["egg", "peanut"]),
        ("shell fish", ["shellfish"]),
        ("Shell-Fish", ["shellfish"]),
        ("crustaceans", ["shellfish"]),
        ("jhinga", ["shellfish"]),
        ("whey", ["dairy"]),
        ("casein", ["dairy"]),
        ("buttermilk", ["dairy"]),
        ("dahi", ["dairy"]),
        ("doodh", ["dairy"]),
        ("malai", ["dairy"]),
        ("khoya", ["dairy"]),
        ("pecans", ["tree_nut"]),
        ("macadamia", ["tree_nut"]),
        ("dry fruits", ["tree_nut"]),
        ("tofu", ["soy"]),
        ("semolina", ["gluten"]),
        ("suji", ["gluten"]),
        ("rava", ["gluten"]),
        ("barley", ["gluten"]),
        ("mungfali", ["peanut"]),
        ("anda", ["egg"]),
        ("cashewnut", ["tree_nut"]),
        ("Cashewnuts", ["tree_nut"]),
        ("soyabean", ["soy"]),
        ("soyabeans", ["soy"]),
        ("moong phali", ["peanut"]),
        ("moongphali", ["peanut"]),
        ("moongfali", ["peanut"]),
        ("moong fali", ["peanut"]),
        ("Mung-Phali", ["peanut"]),
        ("mungphali", ["peanut"]),
        ("mung fali", ["peanut"]),
        ("soja", ["soy"]),
        ("soyabin", ["soy"]),
        ("scallops", ["shellfish"]),
        ("calamari", ["shellfish"]),
        ("octopus", ["shellfish"]),
        ("crayfish", ["shellfish"]),
        ("singdana", ["peanut"]),
        ("oysters", ["shellfish"]),
        ("mussels", ["shellfish"]),
        ("squid", ["shellfish"]),
        ("clams", ["shellfish"]),
        ("molluscs", ["shellfish"]),
        ("mollusk", ["shellfish"]),
    ],
)
def test_allergen_synonyms(entry: str, expected: list[str]) -> None:
    assert normalise_allergens([entry]) == (expected, [])


def test_dataset_vocabulary_maps_to_itself() -> None:
    vocabulary = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"]

    assert normalise_allergens(vocabulary) == (vocabulary, [])


def test_moong_dal_is_not_peanut() -> None:
    assert normalise_allergens(["moong dal"]) == ([], ["moong dal"])


def test_unknown_allergens_are_kept_as_custom() -> None:
    assert normalise_allergens(["Fish", "kiwi  fruit"]) == ([], ["fish", "kiwi fruit"])


def test_a_partly_known_entry_blocks_the_known_part_and_keeps_the_rest() -> None:
    assert normalise_allergens(["peanut and sesame"]) == (["peanut"], ["peanut and sesame"])


def test_blank_and_repeated_entries_add_nothing() -> None:
    assert normalise_allergens(["", "  ", "egg", "Eggs"]) == (["egg"], [])


@pytest.mark.parametrize("entry", ["seafood", "Sea Food", "sea-food"])
def test_seafood_blocks_shellfish_and_is_kept_for_the_fish_rule(entry: str) -> None:
    assert normalise_allergens([entry]) == (["shellfish"], [entry.lower()])


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ("soy milk", ["soy"]),
        ("almond milk", ["tree_nut"]),
        ("almond-milk", ["tree_nut"]),
        ("peanut butter", ["peanut"]),
        ("cashew nuts", ["tree_nut"]),
        ("macadamia nut", ["tree_nut"]),
    ],
)
def test_the_second_word_of_a_plant_food_adds_nothing(entry: str, expected: list[str]) -> None:
    assert normalise_allergens([entry]) == (expected, [])


@pytest.mark.parametrize("entry", ["soy, milk", "soy and milk", "soy/milk", "milk soy"])
def test_separate_foods_in_one_entry_all_count(entry: str) -> None:
    assert normalise_allergens([entry]).known == ["dairy", "soy"]


@pytest.mark.parametrize("entry", ["coconut", "coconuts", "coconut milk", "nutmeg"])
def test_words_that_only_look_like_nuts_or_dairy_stay_custom(entry: str) -> None:
    assert normalise_allergens([entry]) == ([], [entry])


@pytest.mark.parametrize("entry", ["none", "None.", "no", "NIL", "n/a", "N/A", "na", "", " ", "-"])
def test_ways_of_saying_no_allergies_add_nothing(entry: str) -> None:
    assert normalise_allergens([entry]) == ([], [])
