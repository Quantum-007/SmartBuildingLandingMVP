"""Load/throughput benchmark for sustained ingest rate and tail latency."""

from __future__ import annotations

import argparse
import asyncio
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
import uvicorn

from telemetry_stream.config import Settings
from telemetry_stream.server import create_app


@dataclass
class BenchmarkResult:
    messages: int
    concurrency: int
    duration_seconds: float
    throughput_msg_per_sec: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    errors: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "messages": self.messages,
            "concurrency": self.concurrency,
            "duration_seconds": round(self.duration_seconds, 4),
            "throughput_msg_per_sec": round(self.throughput_msg_per_sec, 2),
            "p50_ms": round(self.p50_ms, 3),
            "p95_ms": round(self.p95_ms, 3),
            "p99_ms": round(self.p99_ms, 3),
            "errors": self.errors,
        }


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def sample_frame(index: int) -> dict[str, Any]:
    kind = index % 3
    ts = datetime.now(timezone.utc).isoformat()
    if kind == 0:
        return {
            "frame_type": "building_sensor",
            "building_id": f"bldg-{(index % 12) + 1}",
            "neighborhood_block": f"block-{(index % 4) + 1}",
            "device_id": f"sensor-{(index % 40) + 1}",
            "sensor_type": "power_kw",
            "value": 10.0 + (index % 7),
            "unit": "kW",
            "severity": "info",
            "ts": ts,
        }
    if kind == 1:
        return {
            "frame_type": "microgrid_meter",
            "neighborhood_block": f"block-{(index % 4) + 1}",
            "meter_id": f"meter-{(index % 8) + 1}",
            "building_id": f"bldg-{(index % 12) + 1}",
            "import_kw": 4.2,
            "export_kw": 1.1,
            "voltage_v": 240.1,
            "frequency_hz": 60.0,
            "power_factor": 0.97,
            "severity": "info",
            "ts": ts,
        }
    return {
        "frame_type": "inverter_status",
        "building_id": f"bldg-{(index % 12) + 1}",
        "neighborhood_block": f"block-{(index % 4) + 1}",
        "inverter_id": f"inv-{(index % 6) + 1}",
        "dc_power_kw": 18.4,
        "ac_power_kw": 17.6,
        "efficiency": 0.956,
        "temperature_c": 41.2,
        "status": "online",
        "severity": "info",
        "ts": ts,
    }


async def run_benchmark(
    *,
    base_url: str,
    messages: int,
    concurrency: int,
    timeout: float = 30.0,
    batch_size: int = 1,
) -> BenchmarkResult:
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")
    latencies_ms: list[float] = []
    errors = 0
    accepted = 0
    batches = (messages + batch_size - 1) // batch_size
    queue: asyncio.Queue[int | None] = asyncio.Queue()
    for i in range(batches):
        queue.put_nowait(i)
    for _ in range(concurrency):
        queue.put_nowait(None)

    limits = httpx.Limits(max_connections=concurrency, max_keepalive_connections=concurrency)
    started = time.perf_counter()
    lock = asyncio.Lock()
    async with httpx.AsyncClient(
        base_url=base_url,
        timeout=timeout,
        limits=limits,
        trust_env=False,
    ) as client:

        async def worker() -> None:
            nonlocal errors, accepted
            while True:
                batch_index = await queue.get()
                if batch_index is None:
                    return
                start = batch_index * batch_size
                end = min(messages, start + batch_size)
                frames = [sample_frame(i) for i in range(start, end)]
                payload: dict | list = frames[0] if batch_size == 1 else {"frames": frames}
                t0 = time.perf_counter()
                try:
                    response = await client.post("/v1/ingest", json=payload)
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    if response.status_code != 200:
                        async with lock:
                            errors += len(frames)
                    else:
                        body = response.json()
                        async with lock:
                            accepted += int(body.get("accepted", 0))
                            latencies_ms.append(elapsed_ms)
                except Exception:
                    async with lock:
                        errors += len(frames)

        await asyncio.gather(*(worker() for _ in range(concurrency)))

    duration = time.perf_counter() - started
    throughput = accepted / duration if duration else 0.0
    return BenchmarkResult(
        messages=messages,
        concurrency=concurrency,
        duration_seconds=duration,
        throughput_msg_per_sec=throughput,
        p50_ms=percentile(latencies_ms, 50),
        p95_ms=percentile(latencies_ms, 95),
        p99_ms=percentile(latencies_ms, 99),
        errors=errors,
    )


async def run_inprocess_benchmark(
    messages: int,
    concurrency: int,
    batch_size: int = 1,
) -> BenchmarkResult:
    app = create_app(
        Settings(
            ring_buffer_size=max(messages + 10, 1024),
            ingest_batch_limit=max(batch_size, 1000),
        )
    )
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="on")
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            await asyncio.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        return await run_benchmark(
            base_url=f"http://127.0.0.1:{port}",
            messages=messages,
            concurrency=concurrency,
            batch_size=batch_size,
        )
    finally:
        server.should_exit = True
        await task


def main() -> None:
    parser = argparse.ArgumentParser(description="Telemetry ingest throughput benchmark")
    parser.add_argument("--url", default=None, help="Existing server base URL; default runs in-process")
    parser.add_argument("--messages", type=int, default=10_000)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--min-throughput", type=float, default=2000.0)
    parser.add_argument("--max-p99-ms", type=float, default=50.0)
    args = parser.parse_args()

    if args.url:
        result = asyncio.run(
            run_benchmark(
                base_url=args.url,
                messages=args.messages,
                concurrency=args.concurrency,
                batch_size=args.batch_size,
            )
        )
    else:
        result = asyncio.run(
            run_inprocess_benchmark(args.messages, args.concurrency, args.batch_size)
        )

    print("telemetry benchmark")
    for key, value in result.as_dict().items():
        print(f"  {key}: {value}")
    failed = (
        result.errors > 0
        or result.throughput_msg_per_sec < args.min_throughput
        or result.p99_ms > args.max_p99_ms
    )
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
