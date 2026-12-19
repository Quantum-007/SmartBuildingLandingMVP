"""Process runtime wiring the bus, persistence, and Redis fan-out."""

from __future__ import annotations

import logging
import time
from typing import Any

from telemetry_stream.bus import EventBus
from telemetry_stream.config import Settings
from telemetry_stream.metrics import StreamMetrics
from telemetry_stream.persist import RedisFanout, TimescaleWriter, new_instance_id
from telemetry_stream.schemas import TelemetryEvent, TelemetryFrame, parse_frame

logger = logging.getLogger(__name__)


class Runtime:
    def __init__(self, settings: Settings, metrics: StreamMetrics | None = None) -> None:
        self.settings = settings
        self.metrics = metrics or StreamMetrics()
        self.bus = EventBus(
            ring_buffer_size=settings.ring_buffer_size,
            subscriber_queue_size=settings.subscriber_queue_size,
            backpressure_policy=settings.backpressure_policy,
            slow_consumer_drop_limit=settings.slow_consumer_drop_limit,
            metrics=self.metrics,
        )
        self.writer: TimescaleWriter | None = None
        self.redis: RedisFanout | None = None
        self.instance_id = settings.instance_id or new_instance_id()
        self.started = False

    async def start(self) -> None:
        if self.settings.database_url:
            self.writer = TimescaleWriter(
                self.settings.database_url,
                batch_size=self.settings.persist_batch_size,
                flush_ms=self.settings.persist_flush_ms,
                metrics=self.metrics,
            )
            await self.writer.start()
        if self.settings.redis_url:
            self.redis = RedisFanout(
                self.settings.redis_url,
                self.settings.redis_channel,
                self.instance_id,
            )
            await self.redis.start(self._on_remote_frame)
        self.started = True

    async def stop(self) -> None:
        self.started = False
        if self.redis:
            await self.redis.stop()
            self.redis = None
        if self.writer:
            await self.writer.stop()
            self.writer = None

    async def ingest_payload(self, payload: dict[str, Any], *, propagate: bool = True) -> TelemetryEvent:
        frame = parse_frame(payload)
        return await self.ingest_frame(frame, propagate=propagate)

    async def ingest_frame(self, frame: TelemetryFrame, *, propagate: bool = True) -> TelemetryEvent:
        started = time.perf_counter()
        event = await self.bus.publish(frame)
        if self.writer:
            self.writer.enqueue(event)
        if propagate and self.redis:
            await self.redis.publish(event)
        self.metrics.ingest_latency.observe(time.perf_counter() - started)
        return event

    async def _on_remote_frame(self, frame: TelemetryFrame) -> None:
        await self.ingest_frame(frame, propagate=False)

    async def readiness(self) -> dict[str, Any]:
        checks: dict[str, Any] = {"bus": self.started}
        healthy = self.started
        if self.writer:
            try:
                checks["timescaledb"] = await self.writer.ping()
            except Exception as exc:  # pragma: no cover - production path
                checks["timescaledb"] = False
                checks["timescaledb_error"] = str(exc)
            healthy = healthy and bool(checks["timescaledb"])
        if self.redis:
            try:
                checks["redis"] = await self.redis.ping()
            except Exception as exc:  # pragma: no cover - production path
                checks["redis"] = False
                checks["redis_error"] = str(exc)
            healthy = healthy and bool(checks["redis"])
        return {"ready": healthy, "checks": checks, "seq": self.bus.latest_seq}
