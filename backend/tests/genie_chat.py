"""A signed-in website user chatting with Genie, whose model follows a script."""

import asyncio
import copy
import json
from collections import deque
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

import httpx2

from app.agent.model import Cause, ModelUnavailable, Reply, Usage
from tests.live_server import LiveServer

RESTAURANT = "R001"
DOSA = "D0001"  # ₹343, no tagged allergens, not Jain-friendly
IDLI = "D0005"  # ₹286, Jain-friendly
LEMON_RICE = "D0010"  # ₹228, peanut

USAGE = Usage(input=100, cache_write=200, cache_read=300, output=50)


@dataclass
class Step:
    """One model reply. It can wait first, or break off after its text."""

    text: str = ""
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    wait_for: asyncio.Event | None = None
    starts: bool = True
    fails: bool = False
    cause: Cause = "request"


def says(text: str, **options: Any) -> Step:
    return Step(text=text, **options)


def calls(*tools: tuple[str, dict[str, Any]], **options: Any) -> Step:
    return Step(calls=list(tools), **options)


def add(dish_id: str = DOSA, quantity: int = 1) -> tuple[str, dict[str, Any]]:
    wanted = {"dish_id": dish_id, "restaurant_id": RESTAURANT, "quantity": quantity}
    return "add_to_cart", wanted


def preview(message: str = "A crisp dosa for you.") -> tuple[str, dict[str, Any]]:
    return "preview_order", {"message": message}


@dataclass
class Request:
    system: str
    tools: list[dict[str, Any]]
    messages: list[dict[str, Any]]
    may_use_tools: bool

    @property
    def last_text(self) -> str:
        """The newest thing in the conversation, as one string."""
        return json.dumps(self.messages[-1], ensure_ascii=False)


class ScriptedModel:
    def __init__(self) -> None:
        self.steps: deque[Step] = deque()
        self.requests: list[Request] = []
        self.calls_made = 0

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
        self.requests.append(Request(system, tools, copy.deepcopy(messages), may_use_tools))
        step = self.steps.popleft()
        if step.starts:
            on_input(Usage(USAGE.input, USAGE.cache_write, USAGE.cache_read, output=1))
        if step.wait_for is not None:
            await step.wait_for.wait()
        content: list[dict[str, Any]] = [{"type": "thinking", "thinking": "", "signature": "s"}]
        if step.text:
            on_text(step.text)
            content.append({"type": "text", "text": step.text})
        if step.fails:
            raise ModelUnavailable("scripted", charged=True, cause=step.cause)
        for name, arguments in step.calls:
            self.calls_made += 1
            call_id = f"toolu_{self.calls_made}"
            content.append({"type": "tool_use", "id": call_id, "name": name, "input": arguments})
        return Reply(content, "tool_use" if step.calls else "end_turn", USAGE)


@dataclass
class Answer:
    events: list[tuple[str, dict[str, Any]]]
    raw: str

    @property
    def names(self) -> list[str]:
        return [name for name, _ in self.events]

    @property
    def text(self) -> str:
        return "".join(data["text"] for data in self.all("text"))

    @property
    def ending(self) -> str:
        """How it ended: the reason for done, or the code for an error."""
        name, data = self.events[-1]
        assert name in {"done", "error"}
        ending: str = data["reason"] if name == "done" else data["code"]
        return ending

    @property
    def tools(self) -> list[str]:
        return [data["tool"] for data in self.all("tool_call")]

    @property
    def failures(self) -> list[str]:
        return [data["code"] for data in self.all("tool_result") if not data["ok"]]

    def all(self, wanted: str) -> list[dict[str, Any]]:
        return [data for name, data in self.events if name == wanted]

    def one(self, wanted: str) -> dict[str, Any]:
        [data] = self.all(wanted)
        return data


def read_events(raw: str) -> Answer:
    events = []
    for chunk in raw.split("\n\n"):
        if chunk.startswith("event: "):
            name, data = chunk.split("\n")
            events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return Answer(events, raw)


class Diner:
    def __init__(
        self, server: LiveServer, model: ScriptedModel, http: httpx2.AsyncClient, token: str
    ) -> None:
        self.server = server
        self.model = model
        self.http = http
        self.token = token
        self.chat_id = ""

    @property
    def chat_url(self) -> str:
        return f"/api/genie/conversations/{self.chat_id}"

    async def new_chat(self) -> None:
        response = await self.http.post("/api/genie/conversations")
        assert response.status_code == 201, response.text
        self.chat_id = response.json()["id"]

    async def say(self, text: str, *steps: Step, retry: bool = False) -> Answer:
        """Send a message, with the model replies it should lead to."""
        self.model.steps.extend(steps)
        body = {"text": text, "retry": retry}
        response = await self.http.post(f"{self.chat_url}/messages", json=body)
        return self.read(response)

    async def press_order(self, confirmation_id: str, *ticked: str) -> Answer:
        body = {"confirmation_id": confirmation_id, "ticked": list(ticked)}
        return self.read(await self.http.post(f"{self.chat_url}/order", json=body))

    async def renew_ticket(self) -> Answer:
        return self.read(await self.http.post(f"{self.chat_url}/ticket"))

    def read(self, response: httpx2.Response) -> Answer:
        assert response.status_code == 200, response.text
        assert not self.model.steps, "The model wasn't asked as often as the script expected."
        return read_events(response.text)

    async def saved_chat(self) -> dict[str, Any]:
        saved: dict[str, Any] = (await self.http.get(self.chat_url)).json()
        return saved

    async def change_profile(self, **changes: Any) -> None:
        response = await self.http.patch("/api/me", json=changes)
        assert response.status_code == 200, response.text

    async def cart_total(self) -> int:
        total: int = (await self.http.get("/api/cart")).json()["total"]
        return total

    async def latest_order(self) -> dict[str, Any] | None:
        response = await self.http.get("/api/orders/latest")
        order: dict[str, Any] = response.json()
        return order if response.status_code == 200 else None


@asynccontextmanager
async def sit_down(
    server: LiveServer, model: ScriptedModel, **profile: Any
) -> AsyncIterator[Diner]:
    token = await server.new_token(**profile)
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx2.AsyncClient(base_url=server.url, headers=headers, timeout=30) as http:
        diner = Diner(server, model, http, token)
        await diner.new_chat()
        yield diner


async def order_dosa(diner: Diner, quantity: int = 1) -> Answer:
    return await diner.say("a dosa please", calls(add(quantity=quantity)), calls(preview()))
