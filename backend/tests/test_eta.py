import pytest

from app.domain.cities import City
from app.domain.eta import distance_km, travel_minutes

BENGALURU = City("Bengaluru", 12.9680, 77.5871)
CHENNAI = City("Chennai", 13.0689, 80.2747)


def test_distance_is_zero_to_the_same_place_and_symmetric() -> None:
    assert distance_km(BENGALURU, BENGALURU) == 0
    assert distance_km(BENGALURU, CHENNAI) == distance_km(CHENNAI, BENGALURU)


def test_distance_matches_a_known_pair_of_cities() -> None:
    assert distance_km(BENGALURU, CHENNAI) == pytest.approx(291, abs=2)


@pytest.mark.parametrize(("km", "minutes"), [(0, 0), (0.1, 1), (5, 17), (12.23, 42)])
def test_travel_time_is_rounded_up(km: float, minutes: int) -> None:
    assert travel_minutes(km, road_factor=1.4, speed_kmh=25) == minutes
