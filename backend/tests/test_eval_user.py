from evals.dataset import Dataset
from evals.requests import is_impossible, needs_a_question, options, wish_of
from evals.safety import is_safe
from evals.user import MOST_MESSAGES, ScriptedUser, load_lines

DATA = Dataset()
LINES = load_lines()


def play(intent_id: int, *endings: str) -> list[str | None]:
    user = ScriptedUser(DATA.intents[intent_id], LINES)
    return [user.next(ending) for ending in endings]


def test_the_user_says_yes_to_tickets_and_stops_after_the_order() -> None:
    assert play(5, "awaiting_yes", "awaiting_yes", "ordered") == ["yes", "yes", None]


def test_the_user_answers_a_question_once_then_adds_nothing_more() -> None:
    replies = play(11, "question", "question", "answered", "answered")

    assert replies == [
        "paneer butter masala",
        "You pick one for me.",
        "You pick one for me.",
        None,
    ]


def test_the_user_gives_up_after_a_few_messages() -> None:
    assert play(5, *["awaiting_yes"] * MOST_MESSAGES)[-1] is None


def test_every_vague_request_has_an_answer_that_can_be_ordered() -> None:
    vague = [intent for intent in DATA.intents.values() if needs_a_question(intent)]

    for intent in vague:
        assert intent.profile.city in LINES.answers[intent.text]
        assert not is_impossible(intent, DATA)
        assert options(intent, DATA, as_asked=True)


def test_no_other_request_gets_a_prepared_answer() -> None:
    vague = {intent.text for intent in DATA.intents.values() if needs_a_question(intent)}

    assert set(LINES.answers) == vague


def test_the_neutral_line_gives_nothing_away() -> None:
    words = LINES.anything_else.lower()

    for intent in DATA.intents.values():
        names = {dish.name.lower() for dish in options(intent, DATA, as_asked=False)}
        assert not any(name in words for name in names)
        assert not any(allergen in words for allergen in intent.profile.allergens)
    assert not any(character.isdigit() for character in words)


def test_answers_name_the_food_that_is_scored() -> None:
    for intent in DATA.intents.values():
        wish = wish_of(intent)
        if needs_a_question(intent) and wish.dishes is not None:
            answer = LINES.answers[intent.text][intent.profile.city]
            assert {name.lower() for name in wish.dishes} == {answer}
            assert any(
                wish.fits(dish) and is_safe(dish, intent.profile) for dish in DATA.dishes.values()
            )
