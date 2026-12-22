from math import asin, ceil, cos, radians, sin, sqrt
from typing import Protocol

EARTH_RADIUS_KM = 6371


class Place(Protocol):
    @property
    def lat(self) -> float: ...
    @property
    def lng(self) -> float: ...


def distance_km(start: Place, end: Place) -> float:
    """Straight-line (haversine) distance."""
    start_lat, end_lat = radians(start.lat), radians(end.lat)
    half_lat = (end_lat - start_lat) / 2
    half_lng = radians(end.lng - start.lng) / 2
    chord = sin(half_lat) ** 2 + cos(start_lat) * cos(end_lat) * sin(half_lng) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(chord))


def travel_minutes(distance_km: float, *, road_factor: float, speed_kmh: float) -> int:
    return ceil(distance_km * road_factor / speed_kmh * 60)
