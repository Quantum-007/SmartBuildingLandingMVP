# Telemetry Stream

Production async ingestion and real-time fan-out for:

- Building sensor frames (temperature, humidity, occupancy, air quality, power)
- Neighborhood microgrid meter frames (import/export, voltage, frequency)
- Inverter status frames (DC/AC power, efficiency, faults)

## Run locally

```bash
python -m pip install -e ".[dev]"
python -m telemetry_stream
```

The ASGI server listens on `0.0.0.0:8080` by default.

| Endpoint | Purpose |
| --- | --- |
| `POST /v1/ingest` | Validate and publish one frame or a batch |
| `GET /v1/stream/sse` | Server-Sent Events with topic filters and replay |
| `WS /v1/stream/ws` | WebSocket stream with topic filters and replay |
| `GET /v1/replay` | Ring-buffer replay for reconnect catch-up |
| `GET /metrics` | Prometheus metrics |
| `GET /healthz` | Liveness |
| `GET /readyz` | Readiness (bus, optional Redis/TimescaleDB) |

Topic filters (query string): `building_id`, `neighborhood_block`, `severity`, `min_severity`, `frame_type`, `since`.

SSE reconnects honor the `Last-Event-ID` header. WebSocket clients pass `since=<seq>`.

## Benchmark

```bash
python -m telemetry_stream.benchmark --messages 20000 --concurrency 8 --batch-size 25
```

The script reports sustained ingest rate and p50/p95/p99 latency.

## Tests

```bash
pytest -q
```

Optional production wiring: set `TELEMETRY_DATABASE_URL` and `TELEMETRY_REDIS_URL` (see `infra/README.md`).
