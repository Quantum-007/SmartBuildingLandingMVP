import asyncio

import pytest

from telemetry_stream.bus import TopicFilter
from telemetry_stream.config import Settings
from telemetry_stream.schemas import parse_frame
from telemetry_stream.server import create_app
from tests.conftest import sensor_frame


@pytest.mark.asyncio
async def test_slow_subscriber_does_not_block_ingest_or_fast_consumer():
    settings = Settings(
        ring_buffer_size=128,
        subscriber_queue_size=2,
        backpressure_policy="drop_oldest",
        slow_consumer_drop_limit=1000,
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        runtime = app.state.runtime
        slow = runtime.bus.subscribe(TopicFilter(), transport="test", queue_size=2)
        fast = runtime.bus.subscribe(TopicFilter(), transport="test", queue_size=64)

        async def drain_fast():
            received = []
            while len(received) < 20:
                item = await asyncio.wait_for(fast.queue.get(), timeout=1)
                if item is not None:
                    received.append(item)
            return received

        consumer = asyncio.create_task(drain_fast())
        for i in range(20):
            await runtime.ingest_frame(parse_frame(sensor_frame(value=float(i))))
        received = await consumer
        assert len(received) == 20
        assert received[-1].seq == 20
        assert slow.dropped > 0
        metrics = app.state.metrics.render().decode()
        assert "telemetry_dropped_total" in metrics
        runtime.bus.unsubscribe(slow)
        runtime.bus.unsubscribe(fast)
