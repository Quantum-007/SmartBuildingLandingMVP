import pytest

from tests.conftest import inverter_frame, meter_frame, sensor_frame


@pytest.mark.asyncio
async def test_healthz_and_readyz(client):
    health = await client.get("/healthz")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert "seq" in body

    ready = await client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json()["ready"] is True


@pytest.mark.asyncio
async def test_metrics_prometheus_format(client):
    ingest = await client.post("/v1/ingest", json=sensor_frame())
    assert ingest.status_code == 200
    metrics = await client.get("/metrics")
    assert metrics.status_code == 200
    text = metrics.text
    assert "telemetry_ingest_total" in text
    assert "telemetry_ingest_latency_seconds" in text
    assert "telemetry_ring_buffer_occupancy" in text
    assert "# TYPE telemetry_ingest_total counter" in text


@pytest.mark.asyncio
async def test_ingest_single_and_batch(client):
    single = await client.post("/v1/ingest", json=sensor_frame())
    assert single.status_code == 200
    assert single.json()["accepted"] == 1

    batch = await client.post(
        "/v1/ingest",
        json={"frames": [meter_frame(), inverter_frame()]},
    )
    assert batch.status_code == 200
    assert batch.json()["accepted"] == 2
    assert batch.json()["latest_seq"] == 3


@pytest.mark.asyncio
async def test_ingest_schema_validation(client):
    bad = sensor_frame()
    del bad["value"]
    response = await client.post("/v1/ingest", json=bad)
    assert response.status_code == 422

    metrics = await client.get("/metrics")
    assert "telemetry_ingest_rejected_total" in metrics.text


@pytest.mark.asyncio
async def test_replay_endpoint_filters_and_gap(client):
    for i in range(6):
        payload = sensor_frame(building_id="bldg-1" if i % 2 == 0 else "bldg-2", value=float(i))
        response = await client.post("/v1/ingest", json=payload)
        assert response.status_code == 200

    replay = await client.get("/v1/replay", params={"since": 0, "building_id": "bldg-1"})
    assert replay.status_code == 200
    events = replay.json()["events"]
    assert events
    assert all(event["building_id"] == "bldg-1" for event in events)

    later = await client.get("/v1/replay", params={"since": 4})
    assert [event["seq"] for event in later.json()["events"]] == [5, 6]
