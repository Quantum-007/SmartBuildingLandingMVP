"""Async fan-out event bus with ring-buffer replay and subscriber backpressure."""

from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
from typing import Iterable, Literal

from telemetry_stream.metrics import StreamMetrics
from telemetry_stream.schemas import (
    SEVERITY_RANK,
    AlertSeverity,
    FrameType,
    TelemetryEvent,
    TelemetryFrame,
    frame_block,
    frame_building_id,
    utcnow,
)

BackpressurePolicy = Literal["drop_oldest", "drop_newest", "disconnect"]


@dataclass(slots=True)
class TopicFilter:
    building_id: str | None = None
    neighborhood_block: str | None = None
    severity: AlertSeverity | None = None
    min_severity: AlertSeverity | None = None
    frame_type: FrameType | None = None

    def matches(self, event: TelemetryEvent) -> bool:
        frame = event.frame
        if self.building_id and frame_building_id(frame) != self.building_id:
            return False
        if self.neighborhood_block and frame_block(frame) != self.neighborhood_block:
            return False
        if self.frame_type and frame.frame_type != self.frame_type:
            return False
        if self.severity and frame.severity != self.severity:
            return False
        if self.min_severity and SEVERITY_RANK[frame.severity] < SEVERITY_RANK[self.min_severity]:
            return False
        return True


@dataclass
class ReplayResult:
    events: list[TelemetryEvent]
    gap: bool
    oldest_seq: int | None
    latest_seq: int


class RingBuffer:
    """Fixed-capacity sequence-addressable replay buffer."""

    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("ring buffer capacity must be >= 1")
        self.capacity = capacity
        self._events: deque[TelemetryEvent] = deque(maxlen=capacity)
        self._seq = 0

    @property
    def latest_seq(self) -> int:
        return self._seq

    @property
    def oldest_seq(self) -> int | None:
        if not self._events:
            return None
        return self._events[0].seq

    def __len__(self) -> int:
        return len(self._events)

    def append(self, frame: TelemetryFrame) -> TelemetryEvent:
        self._seq += 1
        event = TelemetryEvent(seq=self._seq, ingested_at=utcnow(), frame=frame)
        self._events.append(event)
        return event

    def replay_since(
        self,
        since: int,
        topic_filter: TopicFilter | None = None,
        limit: int | None = None,
    ) -> ReplayResult:
        oldest = self.oldest_seq
        gap = bool(oldest is not None and since < oldest - 1)
        matched: list[TelemetryEvent] = []
        for event in self._events:
            if event.seq <= since:
                continue
            if topic_filter and not topic_filter.matches(event):
                continue
            matched.append(event)
            if limit is not None and len(matched) >= limit:
                break
        return ReplayResult(
            events=matched,
            gap=gap,
            oldest_seq=oldest,
            latest_seq=self._seq,
        )


@dataclass
class Subscriber:
    subscriber_id: int
    topic_filter: TopicFilter
    queue: asyncio.Queue[TelemetryEvent | None]
    transport: str
    policy: BackpressurePolicy
    drop_limit: int
    dropped: int = 0
    delivered: int = 0
    closed: bool = False
    metrics: StreamMetrics | None = field(default=None, repr=False)

    def enqueue(self, event: TelemetryEvent) -> bool:
        if self.closed:
            return False
        if not self.topic_filter.matches(event):
            return False
        try:
            self.queue.put_nowait(event)
            self.delivered += 1
            if self.metrics:
                self.metrics.fanout_total.inc()
            return True
        except asyncio.QueueFull:
            return self._handle_full(event)

    def _handle_full(self, event: TelemetryEvent) -> bool:
        if self.metrics:
            self.metrics.dropped_total.labels(policy=self.policy).inc()
        if self.policy == "drop_newest":
            self.dropped += 1
            self._maybe_disconnect()
            return False
        if self.policy == "disconnect":
            self.dropped += 1
            self.close(slow_consumer=True)
            return False
        # drop_oldest: make room, then enqueue the newest event
        try:
            self.queue.get_nowait()
        except asyncio.QueueEmpty:
            pass
        self.dropped += 1
        try:
            self.queue.put_nowait(event)
            self.delivered += 1
            if self.metrics:
                self.metrics.fanout_total.inc()
            self._maybe_disconnect()
            return True
        except asyncio.QueueFull:
            self._maybe_disconnect()
            return False

    def _maybe_disconnect(self) -> None:
        if self.dropped >= self.drop_limit:
            self.close(slow_consumer=True)

    def close(self, *, slow_consumer: bool = False) -> None:
        if self.closed:
            return
        self.closed = True
        if slow_consumer and self.metrics:
            self.metrics.disconnect_total.inc()
        try:
            self.queue.put_nowait(None)
        except asyncio.QueueFull:
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
            try:
                self.queue.put_nowait(None)
            except asyncio.QueueFull:
                pass


class EventBus:
    def __init__(
        self,
        *,
        ring_buffer_size: int = 100_000,
        subscriber_queue_size: int = 1024,
        backpressure_policy: BackpressurePolicy = "drop_oldest",
        slow_consumer_drop_limit: int = 10_000,
        metrics: StreamMetrics | None = None,
    ) -> None:
        self.buffer = RingBuffer(ring_buffer_size)
        self.subscriber_queue_size = subscriber_queue_size
        self.backpressure_policy = backpressure_policy
        self.slow_consumer_drop_limit = slow_consumer_drop_limit
        self.metrics = metrics
        self._subscribers: dict[int, Subscriber] = {}
        self._next_subscriber_id = 1
        self._lock = asyncio.Lock()

    @property
    def latest_seq(self) -> int:
        return self.buffer.latest_seq

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)

    def subscribe(
        self,
        topic_filter: TopicFilter | None = None,
        *,
        transport: str = "internal",
        queue_size: int | None = None,
        policy: BackpressurePolicy | None = None,
    ) -> Subscriber:
        subscriber = Subscriber(
            subscriber_id=self._next_subscriber_id,
            topic_filter=topic_filter or TopicFilter(),
            queue=asyncio.Queue(maxsize=queue_size or self.subscriber_queue_size),
            transport=transport,
            policy=policy or self.backpressure_policy,
            drop_limit=self.slow_consumer_drop_limit,
            metrics=self.metrics,
        )
        self._next_subscriber_id += 1
        self._subscribers[subscriber.subscriber_id] = subscriber
        if self.metrics:
            self.metrics.subscribers.labels(transport=transport).inc()
        return subscriber

    def unsubscribe(self, subscriber: Subscriber) -> None:
        removed = self._subscribers.pop(subscriber.subscriber_id, None)
        subscriber.close()
        if removed and self.metrics:
            self.metrics.subscribers.labels(transport=subscriber.transport).dec()

    async def publish(self, frame: TelemetryFrame) -> TelemetryEvent:
        async with self._lock:
            event = self.buffer.append(frame)
            subscribers = list(self._subscribers.values())
        if self.metrics:
            self.metrics.ingest_total.labels(frame_type=str(frame.frame_type.value)).inc()
            self.metrics.ring_buffer_occupancy.set(len(self.buffer))
        for subscriber in subscribers:
            subscriber.enqueue(event)
        return event

    async def publish_many(self, frames: Iterable[TelemetryFrame]) -> list[TelemetryEvent]:
        events: list[TelemetryEvent] = []
        for frame in frames:
            events.append(await self.publish(frame))
        return events

    def replay(
        self,
        since: int = 0,
        topic_filter: TopicFilter | None = None,
        limit: int | None = None,
    ) -> ReplayResult:
        result = self.buffer.replay_since(since, topic_filter, limit)
        if self.metrics:
            if result.events:
                self.metrics.replay_total.inc(len(result.events))
            if result.gap:
                self.metrics.replay_gap_total.inc()
        return result
