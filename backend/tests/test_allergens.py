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
    ],
)
def test_allergen_synonyms(entry: str, expected: list[str]) -> None:
    assert normalise_allergens([entry]) == (expected, [])


def test_dataset_vocabulary_maps_to_itself() -> None:
    vocabulary = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"]

    assert normalise_allergens(vocabulary) == (vocabulary, [])


def test_unknown_allergens_are_kept_as_custom() -> None:
    assert normalise_allergens(["Fish", "kiwi  fruit"]) == ([], ["fish", "kiwi fruit"])


def test_a_partly_known_entry_blocks_the_known_part_and_keeps_the_rest() -> None:
    assert normalise_allergens(["peanut and sesame"]) == (["peanut"], ["peanut and sesame"])


def test_blank_and_repeated_entries_add_nothing() -> None:
    assert normalise_allergens(["", "  ", "egg", "Eggs"]) == (["egg"], [])
