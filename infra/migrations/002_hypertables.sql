-- Building, neighborhood, and inverter telemetry hypertables.

CREATE TABLE IF NOT EXISTS building_telemetry (
    ts TIMESTAMPTZ NOT NULL,
    ingest_seq BIGINT NOT NULL,
    building_id TEXT NOT NULL,
    neighborhood_block TEXT,
    device_id TEXT NOT NULL,
    sensor_type TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    unit TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'info',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb
);

SELECT create_hypertable(
    'building_telemetry',
    'ts',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

CREATE INDEX IF NOT EXISTS building_telemetry_building_ts_idx
    ON building_telemetry (building_id, ts DESC);
CREATE INDEX IF NOT EXISTS building_telemetry_block_ts_idx
    ON building_telemetry (neighborhood_block, ts DESC);
CREATE INDEX IF NOT EXISTS building_telemetry_device_ts_idx
    ON building_telemetry (device_id, ts DESC);
CREATE INDEX IF NOT EXISTS building_telemetry_severity_ts_idx
    ON building_telemetry (severity, ts DESC);

CREATE TABLE IF NOT EXISTS neighborhood_telemetry (
    ts TIMESTAMPTZ NOT NULL,
    ingest_seq BIGINT NOT NULL,
    neighborhood_block TEXT NOT NULL,
    meter_id TEXT NOT NULL,
    building_id TEXT,
    import_kw DOUBLE PRECISION NOT NULL,
    export_kw DOUBLE PRECISION NOT NULL,
    voltage_v DOUBLE PRECISION NOT NULL,
    frequency_hz DOUBLE PRECISION NOT NULL,
    power_factor DOUBLE PRECISION NOT NULL,
    severity TEXT NOT NULL DEFAULT 'info',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb
);

SELECT create_hypertable(
    'neighborhood_telemetry',
    'ts',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

CREATE INDEX IF NOT EXISTS neighborhood_telemetry_block_ts_idx
    ON neighborhood_telemetry (neighborhood_block, ts DESC);
CREATE INDEX IF NOT EXISTS neighborhood_telemetry_meter_ts_idx
    ON neighborhood_telemetry (meter_id, ts DESC);
CREATE INDEX IF NOT EXISTS neighborhood_telemetry_building_ts_idx
    ON neighborhood_telemetry (building_id, ts DESC);

CREATE TABLE IF NOT EXISTS inverter_status (
    ts TIMESTAMPTZ NOT NULL,
    ingest_seq BIGINT NOT NULL,
    building_id TEXT NOT NULL,
    neighborhood_block TEXT,
    inverter_id TEXT NOT NULL,
    dc_power_kw DOUBLE PRECISION NOT NULL,
    ac_power_kw DOUBLE PRECISION NOT NULL,
    efficiency DOUBLE PRECISION NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    status TEXT NOT NULL,
    fault_code TEXT,
    severity TEXT NOT NULL DEFAULT 'info',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb
);

SELECT create_hypertable(
    'inverter_status',
    'ts',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

CREATE INDEX IF NOT EXISTS inverter_status_building_ts_idx
    ON inverter_status (building_id, ts DESC);
CREATE INDEX IF NOT EXISTS inverter_status_inverter_ts_idx
    ON inverter_status (inverter_id, ts DESC);
CREATE INDEX IF NOT EXISTS inverter_status_block_ts_idx
    ON inverter_status (neighborhood_block, ts DESC);
CREATE INDEX IF NOT EXISTS inverter_status_severity_ts_idx
    ON inverter_status (severity, ts DESC);
