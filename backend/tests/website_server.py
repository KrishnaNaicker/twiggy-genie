"""The real server for the website's browser tests, with a scripted model and a local database.

    uv run python -m tests.website_server

It never reads .env, never calls Claude, and refuses any database that isn't a local test one.
"""

import asyncio
from collections.abc import Callable
from datetime import timedelta
from typing import Any
from uuid import uuid4

import uvicorn
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.__main__ import server_config
from app.agent import history
from app.agent.model import ModelUnavailable, Reply, Usage
from app.db.engine import psycopg_url
from app.db.models import Order
from app.main import create_app
from app.settings import REPO_ROOT, Settings
from seed.load import load_catalogue
from tests.genie_chat import USAGE, Step, calls, says
from tests.local_database import require_local_test_database

PORT = 8217
SITE = "http://localhost:3217"
MAIN_DATABASE = "postgresql://postgres:postgres@127.0.0.1:54329/twiggy_test"
DATABASE = "postgresql://postgres:postgres@127.0.0.1:54329/website_test"

CHAAT_CORNER = "R045"  # Delhi, rated 4.4
PAV_BHAJI = "D1121"  # ₹136, gluten and dairy
PANI_PURI = "D1116"  # ₹136, gluten
ROYAL_CORNER = "R004"  # Hyderabad
CHICKEN_BIRYANI = "D0092"  # Hyderabadi Chicken Biryani (Large), ₹286
VEG_BIRYANI = "D0084"  # Veg Dum Biryani (Special), ₹228, tree nuts
BHEL_PURI = "D1112"  # ₹136, peanut


def add(
    dish_id: str, quantity: int = 1, restaurant_id: str = CHAAT_CORNER
) -> tuple[str, dict[str, Any]]:
    return "add_to_cart", {
        "dish_id": dish_id,
        "restaurant_id": restaurant_id,
        "quantity": quantity,
    }


def ticket(message: str) -> Step:
    return calls(("preview_order", {"message": message}))


# What Genie does for each message. Anything else gets a short answer.
SCENES: dict[str, list[Step]] = {
    "Something spicy under ₹300, here in 30 minutes. I'm veg, no peanuts.": [
        calls(("search_restaurants", {"query": "pav bhaji", "min_spice": 3})),
        calls(("get_menu", {"restaurant_id": CHAAT_CORNER})),
        calls(add(PAV_BHAJI)),
        says(
            "Chaat Corner 45 has a Pav Bhaji that fits. It's ₹136 and 4 out of 5 for spice, so"
            " there's room for one more dish."
        ),
    ],
    "Add their pani puri too.": [
        calls(add(PANI_PURI)),
        ticket("Added the smaller Pani Puri, so both dishes stay under ₹300."),
    ],
    "a pav bhaji please": [calls(add(PAV_BHAJI)), ticket("A buttery Pav Bhaji.")],
    "twenty pav bhajis": [calls(add(PAV_BHAJI, 20)), ticket("A feast.")],
    "bhel puri with peanut": [calls(add(BHEL_PURI)), ticket("A crunchy Bhel Puri.")],
    "surprise me": [calls(("ask_user", {"question": "Sweet or spicy?"}))],
    "add a chicken roll": [
        calls(add("D1119")),
        says("That one has chicken, so I left it out."),
    ],
    "show me some paneer dishes": [
        calls(("search_restaurants", {"query": "paneer"})),
        says(
            "Three places in Delhi have **paneer dishes** that fit you:\n\n"
            "1. **Dragon Express 9** (rated 4.7)\n"
            "   - Paneer Butter Masala (Combo): ₹341, spice 2 of 5\n"
            "   - Kadai Paneer (Combo): ₹409, spice 4 of 5\n"
            "2. **Tadka Express 33** (rated 4.3)\n"
            "   - Paneer Butter Masala: ₹184, spice 1 of 5\n"
            "   - Kadai Paneer (Regular): ₹231, spice 4 of 5\n"
            "3. **Royal Point 3** (rated 4.2)\n"
            "   - Chilli Paneer: ₹184, spice 3 of 5\n\n"
            "Royal Point 3 has the cheapest one with some heat.\nWhich one sounds good?"
        ),
    ],
    "a chicken biryani please": [
        calls(add(CHICKEN_BIRYANI, restaurant_id=ROYAL_CORNER)),
        ticket("A proper Hyderabadi one."),
    ],
    "Swap the Hyderabadi Chicken Biryani (Large) for something that fits my profile.": [
        calls(("update_cart_item", {"dish_id": CHICKEN_BIRYANI, "quantity": 0})),
        calls(add(VEG_BIRYANI, restaurant_id=ROYAL_CORNER)),
        ticket("Swapped it for a Veg Dum Biryani from the same kitchen."),
    ],
    # Stops after its first steps, so that a test can look at Genie at work.
    "take your time": [calls(add(PAV_BHAJI)), Step(text="Let me see")],
    "Add their pani puri too. Take your time.": [
        calls(add(PANI_PURI)),
        Step(text="Added the Pani Puri. Now I'm checking the whole order"),
    ],
    "break down": [calls(add(PAV_BHAJI)), Step(text="I was about to", fails=True)],
}


class SceneModel:
    """Plays the scene for the user's latest message. It keeps no state, so tests can overlap."""

    async def reply(
        self,
        *,
        system: str,
        tools: list[dict[str, Any]],
        messages: list[dict[str, Any]],
        may_use_tools: bool,
        on_input: Callable[[Usage], None],
        on_text: Callable[[str], None],
    ) -> Reply:
        asked = max(
            index for index, message in enumerate(messages) if history.is_from_user(message)
        )
        said = history.user_texts([messages[asked]])[0]
        said = said.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")
        done = sum(message["role"] == "assistant" for message in messages[asked:])
        scene = SCENES.get(said, [says("I can help you find something to eat.")])
        step = scene[min(done, len(scene) - 1)]
        on_input(USAGE)
        await asyncio.sleep(0.15)
        for word in step.text.split(" ") if step.text else []:
            on_text(word if word is step.text.split(" ")[0] else f" {word}")
            await asyncio.sleep(0.01)
        if "take your time" in said.lower() and step.text:
            await asyncio.sleep(30)
        if step.fails:
            raise ModelUnavailable("scripted", charged=True)
        content: list[dict[str, Any]] = []
        if step.text:
            content.append({"type": "text", "text": step.text})
        for name, arguments in step.calls:
            call_id = f"toolu_{uuid4().hex}"
            content.append({"type": "tool_use", "id": call_id, "name": name, "input": arguments})
        return Reply(content, "tool_use" if step.calls else "end_turn", USAGE)


def prepare_database() -> None:
    """Rebuild a database that only this server uses."""
    require_local_test_database(DATABASE)
    main = create_engine(psycopg_url(SecretStr(MAIN_DATABASE)), isolation_level="AUTOCOMMIT")
    with main.connect() as connection:
        connection.execute(text("DROP DATABASE IF EXISTS website_test WITH (FORCE)"))
        connection.execute(text("CREATE DATABASE website_test"))
    main.dispose()
    config = Config(REPO_ROOT / "backend" / "alembic.ini")
    config.attributes["database_url"] = SecretStr(DATABASE)
    command.upgrade(config, "head")
    engine = create_engine(psycopg_url(SecretStr(DATABASE)))
    with Session(engine) as session, session.begin():
        load_catalogue(session)
    engine.dispose()


def add_time_machine(app: FastAPI) -> None:
    """Let a test make an order older, since a real delivery takes minutes."""

    async def age(order_id: str, seconds: int) -> None:
        async with app.state.sessions() as session:
            order = await session.get_one(Order, order_id)
            order.placed_at -= timedelta(seconds=seconds)
            await session.commit()

    app.add_api_route("/test/orders/{order_id}/age", age, methods=["POST"])
    # The MCP app at the end of the list would answer for any path.
    app.router.routes.insert(0, app.router.routes.pop())


def main() -> None:
    prepare_database()
    settings = Settings(
        _env_file=None,
        database_url=SecretStr(DATABASE),
        port=PORT,
        web_origins=SITE,
        eval_tokens_per_minute=100_000,
        signups_per_minute=100_000,
        logins_per_minute=100_000,
        genie_user_usd_per_day=100_000,
        genie_ip_usd_per_day=100_000,
        genie_site_usd_per_day=100_000,
        order_poll_seconds=0.2,
    )
    app = create_app(settings, model=SceneModel())
    add_time_machine(app)
    uvicorn.Server(server_config(app, PORT)).run()


if __name__ == "__main__":
    main()
