"""What the prompt asks for. Only a real run can show that Claude obeys."""

import re

from app.agent.prompt import PROMPT


def test_choices_between_dishes_are_always_a_short_list() -> None:
    rule = next(line for line in PROMPT.splitlines() if "two or more dishes to choose from" in line)
    assert "never write them in a paragraph" in rule
    for part in ("the dish", "price", "restaurant", "rating", "one dish per line", "five at most"):
        assert part in rule


def test_the_list_has_one_example_with_every_part() -> None:
    [example] = re.findall(r"^- \*\*.*$", PROMPT, re.MULTILINE)
    form = r"- \*\*[\w ]+\*\*: ₹\d+, [\w ]+, restaurant rated \d\.\d"
    assert re.fullmatch(form, example)


def test_a_dish_nobody_sells_is_never_blamed_on_the_users_limits() -> None:
    rule = next(line for line in PROMPT.splitlines() if "nobody in the city sells" in line)
    for part in ("that is final", "not their diet", "Don't search for it again", "raise a limit"):
        assert part in rule


def test_the_profiles_budget_is_not_a_price_limit() -> None:
    rule = next(line for line in PROMPT.splitlines() if "never search with it as max_price" in line)
    assert rule.startswith("- Only a price the user says in this chat is a limit.")
    assert "unless the user asks to stay within it" in rule
