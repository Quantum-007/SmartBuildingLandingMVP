"""Optional TimescaleDB persistence and Redis cross-instance fan-out."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any

from telemetry_stream.metrics import StreamMetrics
from telemetry_stream.schemas import (
    BuildingSensorFrame,
    InverterStatusFrame,
    MicrogridMeterFrame,
    TelemetryEvent,
    parse_frame,
)

logger = logging.getLogger(__name__)


class TimescaleWriter:
    def __init__(
        self,
        database_url: str,
        *,
        batch_size: int = 200,
        flush_ms: int = 50,
        metrics: StreamMetrics | None = None,
    ) -> None:
        self.database_url = database_url
        self.batch_size = batch_size
        self.flush_ms = flush_ms
        self.metrics = metrics
        self._queue: asyncio.Queue[TelemetryEvent | None] = asyncio.Queue(maxsize=50_000)
        self._pool: Any = None
        self._task: asyncio.Task[None] | None = None
        self.ready = False

    async def start(self) -> None:
        import asyncpg

        self._pool = await asyncpg.create_pool(self.database_url, min_size=1, max_size=8)
        self._task = asyncio.create_task(self._run(), name="timescale-writer")
        self.ready = True

    async def stop(self) -> None:
        self.ready = False
        await self._queue.put(None)
        if self._task:
            await self._task
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    async def ping(self) -> bool:
        if self._pool is None:
            return False
        async with self._pool.acquire() as conn:
            value = await conn.fetchval("SELECT 1")
        return value == 1

    def enqueue(self, event: TelemetryEvent) -> None:
        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            if self.metrics:
                self.metrics.persist_errors_total.inc()
            logger.warning("persist queue full; dropping seq=%s", event.seq)

    async def _run(self) -> None:
        batch: list[TelemetryEvent] = []
        while True:
            timeout = self.flush_ms / 1000
            try:
                item = await asyncio.wait_for(self._queue.get(), timeout=timeout)
            except TimeoutError:
                if batch:
                    await self._flush(batch)
                    batch = []
                continue
            if item is None:
                if batch:
                    await self._flush(batch)
                return
            batch.append(item)
            if len(batch) >= self.batch_size:
                await self._flush(batch)
                batch = []

    async def _flush(self, batch: list[TelemetryEvent]) -> None:
        if self._pool is None:
            return
        building_rows: list[tuple[Any, ...]] = []
        meter_rows: list[tuple[Any, ...]] = []
        inverter_rows: list[tuple[Any, ...]] = []
        alert_rows: list[tuple[Any, ...]] = []
        for event in batch:
            frame = event.frame
            payload = json.dumps(frame.metadata)
            if isinstance(frame, BuildingSensorFrame):
                building_rows.append(
                    (
                        frame.ts,
                        event.seq,
                        frame.building_id,
                        frame.neighborhood_block,
                        frame.device_id,
                        frame.sensor_type,
                        frame.value,
                        frame.unit,
                        frame.severity.value,
                        payload,
                    )
                )
            elif isinstance(frame, MicrogridMeterFrame):
                meter_rows.append(
                    (
                        frame.ts,
                        event.seq,
                        frame.neighborhood_block,
                        frame.meter_id,
                        frame.building_id,
                        frame.import_kw,
                        frame.export_kw,
                        frame.voltage_v,
                        frame.frequency_hz,
                        frame.power_factor,
                        frame.severity.value,
                        payload,
                    )
                )
            elif isinstance(frame, InverterStatusFrame):
                inverter_rows.append(
                    (
                        frame.ts,
                        event.seq,
                        frame.building_id,
                        frame.neighborhood_block,
                        frame.inverter_id,
                        frame.dc_power_kw,
                        frame.ac_power_kw,
                        frame.efficiency,
                        frame.temperature_c,
                        frame.status,
                        frame.fault_code,
                        frame.severity.value,
                        payload,
                    )
                )
            if frame.severity.value in {"warning", "critical"}:
                alert_rows.append(
                    (
                        frame.ts,
                        frame.severity.value,
                        frame.frame_type.value,
                        getattr(frame, "building_id", None),
                        getattr(frame, "neighborhood_block", None),
                        getattr(frame, "device_id", None)
                        or getattr(frame, "meter_id", None)
                        or getattr(frame, "inverter_id", None),
                        getattr(frame, "fault_code", None) or frame.severity.value,
                        f"{frame.frame_type.value} {frame.severity.value}",
                        payload,
                    )
                )
        try:
            async with self._pool.acquire() as conn:
                if building_rows:
                    await conn.executemany(
                        """
                        INSERT INTO building_telemetry (
                          ts, ingest_seq, building_id, neighborhood_block, device_id,
                          sensor_type, value, unit, severity, payload
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10::jsonb)
                        """,
                        building_rows,
                    )
                    if self.metrics:
                        self.metrics.persist_total.labels(frame_type="building_sensor").inc(
                            len(building_rows)
                        )
                if meter_rows:
                    await conn.executemany(
                        """
                        INSERT INTO neighborhood_telemetry (
                          ts, ingest_seq, neighborhood_block, meter_id, building_id,
                          import_kw, export_kw, voltage_v, frequency_hz, power_factor,
                          severity, payload
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::jsonb)
                        """,
                        meter_rows,
                    )
                    if self.metrics:
                        self.metrics.persist_total.labels(frame_type="microgrid_meter").inc(
                            len(meter_rows)
                        )
                if inverter_rows:
                    await conn.executemany(
                        """
                        INSERT INTO inverter_status (
                          ts, ingest_seq, building_id, neighborhood_block, inverter_id,
                          dc_power_kw, ac_power_kw, efficiency, temperature_c, status,
                          fault_code, severity, payload
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13::jsonb)
                        """,
                        inverter_rows,
                    )
                    if self.metrics:
                        self.metrics.persist_total.labels(frame_type="inverter_status").inc(
                            len(inverter_rows)
                        )
                if alert_rows:
                    await conn.executemany(
                        """
                        INSERT INTO alert_history (
                          ts, severity, source_frame_type, building_id, neighborhood_block,
                          device_id, code, message, payload
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9::jsonb)
                        """,
                        alert_rows,
                    )
        except Exception:
            if self.metrics:
                self.metrics.persist_errors_total.inc()
            logger.exception("failed to persist telemetry batch of %s", len(batch))


class RedisFanout:
    def __init__(self, redis_url: str, channel: str, instance_id: str) -> None:
        self.redis_url = redis_url
        self.channel = channel
        self.instance_id = instance_id
        self._redis: Any = None
        self._pubsub: Any = None
        self._task: asyncio.Task[None] | None = None
        self.ready = False
        self._on_remote = None

    async def start(self, on_remote) -> None:
        from redis.asyncio import Redis

        self._on_remote = on_remote
        self._redis = Redis.from_url(self.redis_url, decode_responses=True)
        await self._redis.ping()
        self._pubsub = self._redis.pubsub()
        await self._pubsub.subscribe(self.channel)
        self._task = asyncio.create_task(self._listen(), name="redis-fanout")
        self.ready = True

    async def stop(self) -> None:
        self.ready = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        if self._pubsub is not None:
            await self._pubsub.unsubscribe(self.channel)
            await self._pubsub.aclose()
        if self._redis is not None:
            await self._redis.aclose()

    async def ping(self) -> bool:
        if self._redis is None:
            return False
        return bool(await self._redis.ping())

    async def publish(self, event: TelemetryEvent) -> None:
        if self._redis is None:
            return
        body = {
            "origin": self.instance_id,
            "seq": event.seq,
            "frame": event.frame.model_dump(mode="json"),
        }
        await self._redis.publish(self.channel, json.dumps(body))

    async def _listen(self) -> None:
        assert self._pubsub is not None
        async for message in self._pubsub.listen():
            if message is None or message.get("type") != "message":
                continue
            try:
                payload = json.loads(message["data"])
            except (TypeError, json.JSONDecodeError):
                logger.warning("ignoring malformed redis telemetry payload")
                continue
            if payload.get("origin") == self.instance_id:
                continue
            if self._on_remote is None:
                continue
            frame = parse_frame(payload["frame"])
            await self._on_remote(frame)


def new_instance_id() -> str:
    return str(uuid.uuid4())
