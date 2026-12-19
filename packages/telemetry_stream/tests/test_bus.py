import asyncio

import pytest

from telemetry_stream.bus import EventBus, TopicFilter
from telemetry_stream.metrics import StreamMetrics
from telemetry_stream.schemas import AlertSeverity, FrameType, parse_frame
from tests.conftest import inverter_frame, meter_frame, sensor_frame


@pytest.mark.asyncio
async def test_publish_assigns_monotonic_sequence():
    bus = EventBus(ring_buffer_size=16)
    first = await bus.publish(parse_frame(sensor_frame()))
    second = await bus.publish(parse_frame(meter_frame()))
    assert first.seq == 1
    assert second.seq == 2
    assert bus.latest_seq == 2


@pytest.mark.asyncio
async def test_topic_filter_by_building_block_and_severity():
    bus = EventBus(ring_buffer_size=32)
    building_sub = bus.subscribe(TopicFilter(building_id="bldg-1"))
    block_sub = bus.subscribe(TopicFilter(neighborhood_block="block-b"))
    critical_sub = bus.subscribe(TopicFilter(min_severity=AlertSeverity.CRITICAL))

    await bus.publish(parse_frame(sensor_frame(building_id="bldg-1", neighborhood_block="block-a")))
    await bus.publish(parse_frame(meter_frame(neighborhood_block="block-b", building_id="bldg-9")))
    await bus.publish(
        parse_frame(inverter_frame(building_id="bldg-2", severity="critical", status="fault"))
    )

    building_events = []
    while not building_sub.queue.empty():
        building_events.append(building_sub.queue.get_nowait())
    block_events = []
    while not block_sub.queue.empty():
        block_events.append(block_sub.queue.get_nowait())
    critical_events = []
    while not critical_sub.queue.empty():
        critical_events.append(critical_sub.queue.get_nowait())

    assert [event.frame.building_id for event in building_events] == ["bldg-1"]
    assert [event.frame.neighborhood_block for event in block_events] == ["block-b"]
    assert len(critical_events) == 1
    assert critical_events[0].frame.severity == AlertSeverity.CRITICAL


@pytest.mark.asyncio
async def test_replay_buffer_returns_events_after_sequence():
    bus = EventBus(ring_buffer_size=16)
    for i in range(5):
        await bus.publish(parse_frame(sensor_frame(value=float(i))))
    replay = bus.replay(since=2)
    assert [event.seq for event in replay.events] == [3, 4, 5]
    assert replay.gap is False


@pytest.mark.asyncio
async def test_replay_gap_when_sequence_evicted():
    bus = EventBus(ring_buffer_size=4)
    for i in range(10):
        await bus.publish(parse_frame(sensor_frame(value=float(i))))
    replay = bus.replay(since=1)
    assert replay.gap is True
    assert replay.oldest_seq == 7
    assert [event.seq for event in replay.events] == [7, 8, 9, 10]


@pytest.mark.asyncio
async def test_backpressure_drop_oldest_keeps_newest():
    metrics = StreamMetrics()
    bus = EventBus(
        ring_buffer_size=32,
        subscriber_queue_size=2,
        backpressure_policy="drop_oldest",
        slow_consumer_drop_limit=100,
        metrics=metrics,
    )
    subscriber = bus.subscribe(TopicFilter(), queue_size=2, policy="drop_oldest")
    for i in range(5):
        await bus.publish(parse_frame(sensor_frame(value=float(i))))

    queued = []
    while not subscriber.queue.empty():
        queued.append(subscriber.queue.get_nowait())
    seqs = [event.seq for event in queued if event is not None]
    assert seqs[-1] == 5
    assert subscriber.dropped >= 1
    rendered = metrics.render().decode()
    assert "telemetry_dropped_total" in rendered


@pytest.mark.asyncio
async def test_backpressure_disconnect_slow_consumer():
    bus = EventBus(
        ring_buffer_size=32,
        subscriber_queue_size=1,
        backpressure_policy="disconnect",
        slow_consumer_drop_limit=1,
    )
    subscriber = bus.subscribe(TopicFilter(), queue_size=1, policy="disconnect")
    await bus.publish(parse_frame(sensor_frame(value=1.0)))
    await bus.publish(parse_frame(sensor_frame(value=2.0)))
    assert subscriber.closed is True
    # Drain sentinel or leftover event; consumer is closed.
    items = []
    while not subscriber.queue.empty():
        items.append(subscriber.queue.get_nowait())
    assert None in items or subscriber.closed


@pytest.mark.asyncio
async def test_frame_type_filter():
    bus = EventBus(ring_buffer_size=16)
    subscriber = bus.subscribe(TopicFilter(frame_type=FrameType.INVERTER_STATUS))
    await bus.publish(parse_frame(sensor_frame()))
    await bus.publish(parse_frame(inverter_frame()))
    event = await asyncio.wait_for(subscriber.queue.get(), timeout=1)
    assert event.frame.frame_type == FrameType.INVERTER_STATUS
    assert subscriber.queue.empty()
