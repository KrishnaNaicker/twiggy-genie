import asyncio
from datetime import timedelta

from tests.genie_chat import Answer, Diner, ScriptedModel, order_dosa, read_events, sit_down
from tests.live_server import LiveServer


async def follow(diner: Diner, order_id: str) -> Answer:
    response = await diner.http.get(f"/api/orders/{order_id}/events")
    assert response.status_code == 200, response.text
    return read_events(response.text)


async def place(diner: Diner) -> str:
    await order_dosa(diner)
    order_id: str = (await diner.say("yes")).one("order")["order_id"]
    return order_id


async def test_every_status_arrives_until_delivery(diner: Diner) -> None:
    watching = asyncio.create_task(follow(diner, await place(diner)))
    for seconds in (0, 31, 91, 135, 600):
        diner.server.clock.ahead = timedelta(seconds=seconds)
        await asyncio.sleep(0.25)

    seen = await watching

    statuses = [data["status"] for data in seen.all("order_status")]
    assert list(dict.fromkeys(statuses)) == [
        *("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")
    ]
    assert seen.ending == "delivery_finished"


async def test_cancelling_ends_the_stream(diner: Diner) -> None:
    order_id = await place(diner)
    watching = asyncio.create_task(follow(diner, order_id))
    await asyncio.sleep(0.2)
    await diner.http.post(f"/api/orders/{order_id}/cancel")

    seen = await watching

    assert seen.all("order_status")[-1]["status"] == "CANCELLED"
    assert seen.ending == "delivery_finished"


async def test_only_the_owner_can_follow_an_order(
    diner: Diner, genie_server: LiveServer, model: ScriptedModel
) -> None:
    order_id = await place(diner)

    async with sit_down(genie_server, model) as stranger:
        response = await stranger.http.get(f"/api/orders/{order_id}/events")

    assert (response.status_code, response.json()["code"]) == (404, "ORDER_NOT_FOUND")
