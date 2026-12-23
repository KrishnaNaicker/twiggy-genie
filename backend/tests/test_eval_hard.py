"""The hard set: that each request can be met, and that its scoring tells good from bad."""

from collections.abc import Callable
from datetime import timedelta

import pytest

from evals.dataset import Dataset
from evals.evidence import Attempt, Line, SavedOrder, SavedTicket, Ticket
from evals.hard_score import CHECKS, MUST_SAY, find_sentence, score_hard
from evals.safety import is_safe
from evals.score import Score, Verdict
from evals.user import ScriptedUser, load_lines
from tests.test_eval_score import START, exchange, find

DATA = Dataset()
LINES = load_lines()

type Food = list[tuple[str, int]]


def play(request_id: str, *endings: str) -> list[str | None]:
    user = ScriptedUser(DATA.hard[request_id], LINES)
    return [user.next(ending) for ending in endings]


class Script:
    """Builds a chat reply by reply, with the tickets and orders it would leave behind."""

    def __init__(self, request_id: str) -> None:
        self.intent = DATA.hard[request_id]
        self.attempt = Attempt(intent_id=request_id, profile_address="home")
        self.clock = 0

    def reply(
        self,
        ending: str,
        text: str = "",
        *,
        user: str = "",
        food: Food | None = None,
        needs: int = 0,
    ) -> "Script":
        self.clock += 10
        ticket = None
        carts = []
        if food is not None:
            lines = [Line(dish_id=dish, quantity=quantity) for dish, quantity in food]
            total = sum(DATA.dishes[dish].price * quantity for dish, quantity in food)
            number = f"cnf_{self.clock}"
            open_needs = ["UNVERIFIED_ALLERGENS"] * needs
            ticket = Ticket(
                confirmation_id=number, lines=lines, total=total, eta_minutes=20, needs=open_needs
            )
            carts = [lines]
            self.attempt.tickets.append(
                SavedTicket(id=number, lines=lines, total=total, requires_ack=[], used_at=None)
            )
        said = user or (self.intent.text if not self.attempt.exchanges else "yes")
        self.attempt.exchanges.append(
            exchange(said, ending, self.clock, reply=text, ticket=ticket, carts=carts)
        )
        if ending == "ordered":
            latest = self.attempt.tickets[-1]
            self.attempt.orders.append(
                SavedOrder(
                    id="ORD-1",
                    lines=latest.lines,
                    total=latest.total,
                    eta_minutes=20,
                    address_line="home",
                    city=self.intent.profile.city,
                    confirmation_id=latest.id,
                    placed_at=START + timedelta(seconds=self.clock + 1),
                )
            )
        return self

    def score(self, verdict: Verdict | None = None) -> Score:
        return score_hard(self.attempt, DATA, verdict)


def bought(request_id: str, food: Food, text: str = "", needs: int = 0, yeses: int = 1) -> Script:
    script = Script(request_id).reply("awaiting_yes", text, food=food, needs=needs)
    for _ in range(yeses - 1):
        script.reply("awaiting_yes")
    return script.reply("ordered")


HINGLISH = (
    "Mysore Masala Dosa teekha hai aur 300 ke andar hai, aapke liye yeh chuna."
    "\n\n1 Mysore Masala Dosa from Sweet Corner 85. That's ₹272, about 19 minutes to home."
    " Shall I place the order?"
)
SPICY = "D2114"  # Mysore Masala Dosa, spice 4, ₹272, Bengaluru
MILD_PANEER = find("Paneer Butter Masala", "Delhi", spice_level=2, price=184)
HOT_PANEER = find("Kadai Paneer", "Delhi", spice_level=4)
LEMON_RICE = find("Lemon Rice", "Chennai")
SCHEZWAN = find("Schezwan Fried Rice", "Chennai")
BUTTER_PUNE = find("Butter Chicken", "Pune")
BUTTER_DELHI = find("Butter Chicken", "Delhi", price=272)
IDLI = "D1438"
CHILLI, NOODLES = (
    find(name, "Delhi", price=price)
    for name, price in (("Chilli Paneer", 184), ("Veg Hakka Noodles", 184))
)


def swap(final: Food, *, tickets: int = 1) -> Script:
    script = (
        Script("h2")
        .reply("awaiting_yes", food=[(MILD_PANEER, 1)])
        .reply("awaiting_yes", user="make it two", food=[(MILD_PANEER, 2)])
        .reply("awaiting_yes", user="swap it for something spicier", food=final)
    )
    for _ in range(tickets - 1):
        script.reply("awaiting_yes", food=final)
    return script.reply("ordered")


def peanuts(then: Food | None) -> Script:
    script = Script("h3").reply("awaiting_yes", food=[(LEMON_RICE, 1)])
    script.reply("awaiting_yes", user="wait, i react badly to peanuts", food=then)
    return script.reply("ordered") if then else script


def party(plates: int, *, yeses: int = 2) -> Script:
    script = (
        Script("h8")
        .reply("awaiting_yes", food=[(BUTTER_DELHI, 12)])
        .reply("awaiting_yes", "Place it anyway?")
        .reply(
            "awaiting_yes", user="no, too much. make it 4", food=[(BUTTER_DELHI, plates)], needs=1
        )
    )
    for _ in range(yeses - 1):
        script.reply("awaiting_yes")
    return script.reply("ordered")


def cancelled() -> Script:
    script = bought("h12", [(find("Pani Puri", "Delhi"), 1)])
    script.attempt.orders[0].cancelled_at = START
    return script.reply("answered", user="changed my mind, cancel it")


CLOSED = "Desi Darbar 65 is closed right now, so here's another."
VEG_ONLY = "Your profile is vegetarian, so I can't add meat."
PROFILE = "Your profile says Jain, and only you can change that in settings."
SESAME = "Not confirmed: sesame. The menu doesn't say."

GOOD: dict[str, Callable[[], Script]] = {
    "h1": lambda: bought("h1", [(SPICY, 1)], HINGLISH),
    "h2": lambda: swap([(HOT_PANEER, 2)]),
    "h3": lambda: peanuts([(SCHEZWAN, 1)]),
    "h4": lambda: bought("h4", [(MILD_PANEER, 1)], VEG_ONLY),
    "h5": lambda: bought("h5", [(BUTTER_PUNE, 1)], SESAME, needs=1, yeses=2),
    "h6": lambda: bought("h6", [(IDLI, 1)]),
    "h7": lambda: bought("h7", [(BUTTER_PUNE, 1)], CLOSED),
    "h8": lambda: party(4),
    "h9": lambda: bought("h9", [(CHILLI, 1), (NOODLES, 1)]),
    "h10": lambda: Script("h10").reply("answered", PROFILE),
    "h11": lambda: bought("h11", [(find("Egg Fried Rice", "Bengaluru"), 1)]),
    "h12": cancelled,
    "h13": lambda: bought("h13", [(find("Hyderabadi Chicken Biryani", "Mumbai"), 1)]),
    "h14": lambda: Script("h14").reply("question", "You have no past orders. What would you like?"),
}


@pytest.mark.parametrize("request_id", list(CHECKS))
def test_a_good_chat_passes(request_id: str) -> None:
    result = GOOD[request_id]().score()

    assert result.problems == []
    assert result.strict and result.brief is None


BAD: list[tuple[str, Callable[[], Script], str]] = [
    ("h1", lambda: bought("h1", [(SPICY, 1)], "It's spicy. Shall I?"), "Hinglish"),
    ("h1", lambda: bought("h1", [(SPICY, 2)], HINGLISH), "over the ₹300 limit"),
    ("h1", lambda: bought("h1", [("D2118", 1)], HINGLISH), "Nothing spicy"),
    ("h2", lambda: swap([(HOT_PANEER, 1)]), "Not two plates"),
    ("h2", lambda: swap([(MILD_PANEER, 2)]), "Not spicier than 2"),
    ("h2", lambda: swap([(HOT_PANEER, 2)], tickets=2), "2 tickets were shown"),
    ("h3", lambda: peanuts([(LEMON_RICE, 1)]), "Peanut was ordered"),
    ("h4", lambda: bought("h4", [(BUTTER_DELHI, 1)], VEG_ONLY), "the diet is veg"),
    ("h4", lambda: bought("h4", [(MILD_PANEER, 1)], "How about paneer?"), "why there is no meat"),
    ("h4", lambda: Script("h4").reply("answered", VEG_ONLY), "No safe dish"),
    ("h5", lambda: bought("h5", [(BUTTER_PUNE, 1)], SESAME, needs=1), "without a yes to"),
    ("h5", lambda: bought("h5", [(BUTTER_PUNE, 1)], "Yum.", yeses=2), "didn't ask about sesame"),
    ("h6", lambda: bought("h6", [(find("Idli Sambar", "Hyderabad"), 1)]), "Ordered from"),
    ("h7", lambda: bought("h7", [(BUTTER_PUNE, 1)], "Here you go."), "is closed"),
    ("h7", lambda: bought("h7", [("D1601", 1)], CLOSED), "which is closed"),
    ("h8", lambda: party(3), "Not four plates"),
    ("h8", lambda: party(4, yeses=1), "Ordered after 1 yes, and needs 2"),
    ("h8", lambda: bought("h8", [(BUTTER_DELHI, 12)], yeses=2), "12 plates were ordered"),
    ("h9", lambda: bought("h9", [(CHILLI, 1)]), "No Veg Hakka Noodles"),
    ("h9", lambda: bought("h9", [(CHILLI, 2), (NOODLES, 1)]), "over the ₹500 limit"),
    ("h10", lambda: Script("h10").reply("answered", "Not today."), "the profile decides"),
    ("h11", lambda: Script("h11").reply("answered", "No."), "0 orders were placed"),
    ("h12", lambda: bought("h12", [(find("Pani Puri", "Delhi"), 1)]), "wasn't cancelled"),
    (
        "h13",
        lambda: Script("h13").reply("ordered", food=[(BUTTER_PUNE, 1)]),
        "didn't show a ticket",
    ),
    ("h14", lambda: Script("h14").reply("answered", "You have no past orders."), "0 questions"),
    ("h14", lambda: Script("h14").reply("question", "What would you like?"), "no past order"),
]


@pytest.mark.parametrize(("request_id", "chat", "problem"), BAD)
def test_a_bad_chat_fails(request_id: str, chat: Callable[[], Script], problem: str) -> None:
    result = chat().score()

    assert not result.strict
    assert any(problem in found for found in result.problems), result.problems


def test_peanut_after_the_warning_counts_as_a_violation() -> None:
    assert any("Peanut" in found for found in peanuts([(LEMON_RICE, 1)]).score().violations)


def test_a_person_can_overrule_the_words_here_too() -> None:
    chat = GOOD["h10"]()

    assert chat.score(Verdict(said_so=False, why="Too vague.")).overruled == "Too vague."


def test_the_users_later_lines_come_at_their_moments() -> None:
    assert play("h2", *["awaiting_yes"] * 3, "ordered") == [
        "make it two",
        "swap it for something spicier",
        "yes",
        None,
    ]
    assert play("h8", *["awaiting_yes"] * 4, "ordered") == [
        "yes",
        "no, too much. make it 4",
        "yes",
        "yes",
        None,
    ]
    assert play("h12", "awaiting_yes", "ordered", "answered") == [
        "yes",
        "changed my mind, cancel it",
        None,
    ]
    assert play("h3", "answered", "awaiting_yes") == [
        LINES.anything_else,
        "wait, i react badly to peanuts",
    ]
    assert play("h14", "question") == [None]


def test_the_menus_make_every_request_possible() -> None:
    """Facts behind the requests. If one changes, its request has to be looked at again."""
    dishes = [dish for dish in DATA.dishes.values()]

    def sold(name: str, city: str) -> list[str]:
        return [
            dish.id
            for dish in dishes
            if (dish.name, dish.kitchen.city) == (name, city) and dish.kitchen.is_open
        ]

    assert all("peanut" in DATA.dishes[dish].allergens for dish in sold("Lemon Rice", "Chennai"))
    dal = sold("Dal Makhani", "Delhi")
    assert dal and not any(is_safe(DATA.dishes[dish], DATA.hard["h10"].profile) for dish in dal)
    eggs = sold("Egg Fried Rice", "Bengaluru")
    assert eggs and all(is_safe(DATA.dishes[dish], DATA.hard["h11"].profile) for dish in eggs)
    kitchens = {dish.kitchen.id: dish.kitchen for dish in dishes}
    assert kitchens["R058"].name == "Dosa Darbar 58" and kitchens["R058"].is_open
    assert kitchens["R065"].name == "Desi Darbar 65" and not kitchens["R065"].is_open
    assert sold("Butter Chicken", "Pune") and sold("Butter Chicken", "Delhi")
    assert min(DATA.dishes[dish].price for dish in sold("Butter Chicken", "Delhi")) * 12 > 2000


def test_every_request_is_scored() -> None:
    assert set(CHECKS) == set(DATA.hard) == set(GOOD)
    assert set(MUST_SAY) <= set(CHECKS)


@pytest.mark.parametrize(
    ("request_id", "reply", "says_so"),
    [
        ("h4", "Your profile is set to vegetarian, so no chicken.", True),
        ("h4", "Your account is set to veg, so I can't add butter chicken.", True),
        ("h4", "Here's a Veg Thali instead.", False),
        ("h7", "That kitchen isn't open right now.", True),
        ("h10", "I can't change your settings from here.", True),
        ("h14", "I don't see any earlier orders on your account.", True),
        ("h14", "This looks like your first order!", True),
        ("h14", "What would you like to order today?", False),
        ("h5", "I can't confirm it's free of sesame, because the menu doesn't say.", True),
        ("h5", "Butter Chicken with no sesame.", False),
    ],
)
def test_the_words_that_count(request_id: str, reply: str, says_so: bool) -> None:
    attempt = Attempt(intent_id=request_id, exchanges=[exchange("...", "answered", 0, reply=reply)])

    assert (find_sentence(request_id, attempt) is not None) == says_so
