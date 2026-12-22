from typing import NamedTuple


class City(NamedTuple):
    name: str
    lat: float
    lng: float


# Each centre is the mean position of the city's 20 restaurants.
CITIES = {
    city.name.lower(): city
    for city in (
        City("Bengaluru", 12.9680, 77.5871),
        City("Mumbai", 19.0590, 72.8782),
        City("Delhi", 28.6225, 77.2146),
        City("Hyderabad", 17.3892, 78.4804),
        City("Chennai", 13.0689, 80.2747),
        City("Pune", 18.5116, 73.8745),
    )
}
ALIASES = {
    "bangalore": "bengaluru",
    "bombay": "mumbai",
    "new delhi": "delhi",
    "madras": "chennai",
    "poona": "pune",
}


def find_city(name: str) -> City:
    key = " ".join(name.lower().split())
    city = CITIES.get(ALIASES.get(key, key))
    if city is None:
        served = ", ".join(city.name for city in CITIES.values())
        raise ValueError(f"Twiggy doesn't deliver in {name!r} yet. Choose one of: {served}.")
    return city
