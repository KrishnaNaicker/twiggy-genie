"""What the prompt promises about lists of dishes. Only a real run can show that Claude obeys."""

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
