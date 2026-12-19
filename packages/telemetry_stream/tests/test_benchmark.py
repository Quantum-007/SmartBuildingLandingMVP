import pytest

from telemetry_stream.benchmark import run_inprocess_benchmark


@pytest.mark.asyncio
async def test_inprocess_benchmark_reports_throughput_and_p99():
    single = await run_inprocess_benchmark(messages=800, concurrency=8, batch_size=1)
    assert single.errors == 0
    assert single.throughput_msg_per_sec > 200
    assert single.p99_ms < 50
    assert single.p50_ms > 0

    batched = await run_inprocess_benchmark(messages=2000, concurrency=8, batch_size=25)
    assert batched.errors == 0
    assert batched.throughput_msg_per_sec > 1000
    assert batched.p99_ms < 80
