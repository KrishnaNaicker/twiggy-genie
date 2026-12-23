from typing import Any

import pytest

from app.agent.trace import describe_result


@pytest.mark.parametrize(
    ("places", "summary"),
    [
        (8, "Looked at 8 places in Delhi that fit"),
        (1, "Looked at 1 place in Delhi that fits"),
        (0, "Nothing in Delhi fits that"),
    ],
)
def test_a_search_says_what_it_found(places: int, summary: str) -> None:
    found: dict[str, Any] = {"results": [{}] * places, "applied_filters": {"city": "Delhi"}}
    assert describe_result("search_restaurants", found) == summary
