import asyncio
import json

import httpx
import pytest
import websockets

from tests.conftest import inverter_frame, meter_frame, sensor_frame


async def _read_sse_events(response: httpx.Response, count: int, timeout: float = 3.0):
    events = []
    buffer = ""
    async with asyncio.timeout(timeout):
        async for chunk in response.aiter_text():
            buffer += chunk
            while "\n\n" in buffer:
                raw, buffer = buffer.split("\n\n", 1)
                data_lines = [
                    line[5:].lstrip()
                    for line in raw.splitlines()
                    if line.startswith("data:")
                ]
                event_name = "message"
                event_id = None
                for line in raw.splitlines():
                    if line.startswith("event:"):
                        event_name = line[6:].strip()
                    if line.startswith("id:"):
                        event_id = line[3:].strip()
                if not data_lines:
                    continue
                payload = json.loads("\n".join(data_lines))
                events.append({"event": event_name, "id": event_id, "data": payload})
                if len(events) >= count:
                    return events
    return events


@pytest.mark.asyncio
async def test_websocket_streams_live_events(live_server):
    ws_url = live_server.replace("http://", "ws://") + "/v1/stream/ws"
    async with httpx.AsyncClient(base_url=live_server, timeout=5) as client:
        async with websockets.connect(ws_url) as ws:
            start = json.loads(await ws.recv())
            assert start["type"] == "replay_start"
            live = json.loads(await ws.recv())
            assert live["type"] == "live"
            ingest = await client.post("/v1/ingest", json=sensor_frame(value=23.1))
            assert ingest.status_code == 200
            message = json.loads(await asyncio.wait_for(ws.recv(), timeout=2))
            assert message["type"] == "event"
            assert message["frame_type"] == "building_sensor"
            assert message["value"] == 23.1


@pytest.mark.asyncio
async def test_websocket_topic_filter_and_replay(live_server):
    ws_url = live_server.replace("http://", "ws://") + "/v1/stream/ws?building_id=bldg-1"
    async with httpx.AsyncClient(base_url=live_server, timeout=5) as client:
        await client.post("/v1/ingest", json=sensor_frame(building_id="bldg-1", value=1))
        await client.post("/v1/ingest", json=sensor_frame(building_id="bldg-2", value=2))
        await client.post("/v1/ingest", json=meter_frame(building_id="bldg-1"))
        async with websockets.connect(ws_url) as ws:
            start = json.loads(await ws.recv())
            assert start["type"] == "replay_start"
            assert start["count"] == 2
            first = json.loads(await ws.recv())
            second = json.loads(await ws.recv())
            live = json.loads(await ws.recv())
            assert first["building_id"] == "bldg-1"
            assert second["building_id"] == "bldg-1"
            assert live["type"] == "live"

            await ws.send(json.dumps({"op": "ping"}))
            pong = json.loads(await asyncio.wait_for(ws.recv(), timeout=2))
            assert pong["type"] == "pong"


@pytest.mark.asyncio
async def test_websocket_reconnect_replay_since(live_server):
    async with httpx.AsyncClient(base_url=live_server, timeout=5) as client:
        seqs = []
        for i in range(3):
            response = await client.post("/v1/ingest", json=sensor_frame(value=float(i)))
            seqs.append(response.json()["events"][0]["seq"])
        ws_url = live_server.replace("http://", "ws://") + f"/v1/stream/ws?since={seqs[0]}"
        async with websockets.connect(ws_url) as ws:
            start = json.loads(await ws.recv())
            assert start["count"] == 2
            replayed = [json.loads(await ws.recv()), json.loads(await ws.recv())]
            assert [item["seq"] for item in replayed] == seqs[1:]


@pytest.mark.asyncio
async def test_sse_streams_and_filters_by_severity(live_server):
    async with httpx.AsyncClient(base_url=live_server, timeout=5) as client:
        async with client.stream(
            "GET",
            "/v1/stream/sse",
            params={"min_severity": "warning"},
        ) as response:
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]
            reader = asyncio.create_task(_read_sse_events(response, count=1, timeout=3))
            await asyncio.sleep(0.05)
            await client.post("/v1/ingest", json=sensor_frame(severity="info", value=1))
            await client.post(
                "/v1/ingest",
                json=inverter_frame(severity="critical", status="fault", fault_code="E99"),
            )
            events = await reader
            assert len(events) == 1
            assert events[0]["event"] == "telemetry"
            assert events[0]["data"]["severity"] == "critical"
            assert events[0]["id"] == str(events[0]["data"]["seq"])


@pytest.mark.asyncio
async def test_sse_replay_with_last_event_id(live_server):
    async with httpx.AsyncClient(base_url=live_server, timeout=5) as client:
        first = await client.post("/v1/ingest", json=sensor_frame(value=1))
        second = await client.post("/v1/ingest", json=sensor_frame(value=2))
        third = await client.post("/v1/ingest", json=sensor_frame(value=3))
        last_id = str(first.json()["events"][0]["seq"])
        async with client.stream(
            "GET",
            "/v1/stream/sse",
            headers={"Last-Event-ID": last_id},
        ) as response:
            events = await _read_sse_events(response, count=2, timeout=3)
            seqs = [event["data"]["seq"] for event in events]
            assert seqs == [
                second.json()["events"][0]["seq"],
                third.json()["events"][0]["seq"],
            ]


@pytest.mark.asyncio
async def test_sse_filters_neighborhood_block(live_server):
    async with httpx.AsyncClient(base_url=live_server, timeout=5) as client:
        async with client.stream(
            "GET",
            "/v1/stream/sse",
            params={"neighborhood_block": "block-b"},
        ) as response:
            reader = asyncio.create_task(_read_sse_events(response, count=1, timeout=3))
            await asyncio.sleep(0.05)
            await client.post("/v1/ingest", json=meter_frame(neighborhood_block="block-a"))
            await client.post("/v1/ingest", json=meter_frame(neighborhood_block="block-b", meter_id="meter-9"))
            events = await reader
            assert events[0]["data"]["neighborhood_block"] == "block-b"
            assert events[0]["data"]["meter_id"] == "meter-9"
