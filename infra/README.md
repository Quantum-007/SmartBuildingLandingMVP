# Telemetry infrastructure

Production stack for real-time building and neighborhood microgrid telemetry:

- **telemetry** — FastAPI ingest + WebSocket/SSE fan-out (`packages/telemetry_stream`)
- **timescaledb** — PostgreSQL 16 with TimescaleDB hypertables, continuous aggregates, and retention
- **redis** — cross-instance pub/sub for the streamer

## Layout

```
infra/
  docker-compose.yml
  docker/
    telemetry.Dockerfile
    timescaledb.Dockerfile
    redis.Dockerfile
    redis.conf
  migrations/
    001_extensions.sql
    002_hypertables.sql
    003_continuous_aggregates.sql
    004_retention_policies.sql
    005_dispatch_audit_and_alerts.sql
```

## Schema

| Object | Purpose |
| --- | --- |
| `building_telemetry` | Hypertable of building sensor frames |
| `neighborhood_telemetry` | Hypertable of neighborhood microgrid meter frames |
| `inverter_status` | Hypertable of inverter status frames |
| `*_15m` / `*_1h` | Continuous aggregates for 15-minute and hourly rollups |
| `dispatch_audit_log` | Who dispatched charge/discharge/curtail/island actions |
| `alert_history` | Warning/critical frames retained as alerts |

Raw hypertables compress after 7 days and drop after 90 days. Fifteen-minute rollups keep 180 days; hourly rollups, dispatch audit, and related history keep up to two years.

Migrations run automatically on first TimescaleDB boot via `/docker-entrypoint-initdb.d`.

## Start the stack

From the repository root:

```bash
docker compose -f infra/docker-compose.yml up --build
```

Services:

- Telemetry API: `http://localhost:8080`
- TimescaleDB: `localhost:5432` (`telemetry` / `telemetry`)
- Redis: `localhost:6379`

Health and metrics:

```bash
curl -fsS http://localhost:8080/healthz
curl -fsS http://localhost:8080/readyz
curl -fsS http://localhost:8080/metrics
```

## Ingest and stream

```bash
curl -fsS -X POST http://localhost:8080/v1/ingest \
  -H 'content-type: application/json' \
  -d '{
    "frame_type": "building_sensor",
    "building_id": "bldg-1",
    "neighborhood_block": "block-a",
    "device_id": "temp-1",
    "sensor_type": "temperature",
    "value": 21.5,
    "unit": "C"
  }'

curl -N 'http://localhost:8080/v1/stream/sse?building_id=bldg-1&min_severity=warning'
```

WebSocket clients connect to `/v1/stream/ws` with the same query filters. Reconnecting clients pass `since=<seq>` (WebSocket) or `Last-Event-ID` (SSE) to replay the in-memory ring buffer.

## Local package development

```bash
python -m pip install -e "packages/telemetry_stream/[dev]"
pytest packages/telemetry_stream
python -m telemetry_stream.benchmark --messages 20000 --concurrency 8 --batch-size 25
```

The streamer runs without TimescaleDB or Redis when `TELEMETRY_DATABASE_URL` and `TELEMETRY_REDIS_URL` are unset. Compose sets both so ingest is persisted and fan-out can span replicas.
