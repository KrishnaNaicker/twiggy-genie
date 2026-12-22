import json
from statistics import mean

import pytest

from app.domain.cities import CITIES, find_city
from seed.load import DATASET


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Pune", "Pune"),
        ("  hyderabad ", "Hyderabad"),
        ("Bangalore", "Bengaluru"),
        ("BOMBAY", "Mumbai"),
        ("New  Delhi", "Delhi"),
        ("Madras", "Chennai"),
    ],
)
def test_cities_are_found_by_name_or_alias(name: str, expected: str) -> None:
    assert find_city(name).name == expected


def test_unknown_city_lists_the_ones_we_serve() -> None:
    with pytest.raises(ValueError, match="Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune"):
        find_city("Gurgaon")


def test_centres_are_the_mean_of_each_citys_restaurants() -> None:
    restaurants = json.loads((DATASET / "restaurants.json").read_text(encoding="utf-8"))

    for city in CITIES.values():
        local = [r for r in restaurants if r["city"] == city.name]
        assert city.lat == pytest.approx(mean(r["lat"] for r in local), abs=1e-4)
        assert city.lng == pytest.approx(mean(r["lng"] for r in local), abs=1e-4)
