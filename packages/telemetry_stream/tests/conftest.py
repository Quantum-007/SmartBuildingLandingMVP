from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timezone

import pytest
import pytest_asyncio
import uvicorn
from httpx import ASGITransport, AsyncClient

from telemetry_stream.config import Settings
from telemetry_stream.server import create_app


def utc_ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def sensor_frame(**overrides):
    payload = {
        "frame_type": "building_sensor",
        "building_id": "bldg-1",
        "neighborhood_block": "block-a",
        "device_id": "temp-1",
        "sensor_type": "temperature",
        "value": 21.5,
        "unit": "C",
        "severity": "info",
        "ts": utc_ts(),
    }
    payload.update(overrides)
    return payload


def meter_frame(**overrides):
    payload = {
        "frame_type": "microgrid_meter",
        "neighborhood_block": "block-a",
        "meter_id": "meter-1",
        "building_id": "bldg-1",
        "import_kw": 3.2,
        "export_kw": 0.4,
        "voltage_v": 239.8,
        "frequency_hz": 60.01,
        "power_factor": 0.98,
        "severity": "info",
        "ts": utc_ts(),
    }
    payload.update(overrides)
    return payload


def inverter_frame(**overrides):
    payload = {
        "frame_type": "inverter_status",
        "building_id": "bldg-1",
        "neighborhood_block": "block-a",
        "inverter_id": "inv-1",
        "dc_power_kw": 12.0,
        "ac_power_kw": 11.5,
        "efficiency": 0.95,
        "temperature_c": 39.0,
        "status": "online",
        "severity": "info",
        "ts": utc_ts(),
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def settings() -> Settings:
    return Settings(
        ring_buffer_size=64,
        subscriber_queue_size=8,
        backpressure_policy="drop_oldest",
        slow_consumer_drop_limit=100,
        ingest_batch_limit=50,
        sse_heartbeat_seconds=0.2,
    )


@pytest.fixture
def app(settings: Settings):
    return create_app(settings)


@pytest_asyncio.fixture
async def client(app) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=transport, base_url="http://test") as async_client:
            yield async_client


@pytest.fixture
def live_server(settings: Settings) -> Iterator[str]:
    app = create_app(settings)
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="on")
    server = uvicorn.Server(config)
    loop = asyncio.new_event_loop()

    def _run() -> None:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(server.serve())

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    started = time.time()
    while not server.started:
        if time.time() - started > 5:
            raise RuntimeError("uvicorn failed to start")
        time.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)
