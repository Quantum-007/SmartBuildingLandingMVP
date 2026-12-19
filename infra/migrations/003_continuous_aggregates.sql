-- 15-minute and hourly continuous aggregates for dashboards and dispatch.

CREATE MATERIALIZED VIEW IF NOT EXISTS building_telemetry_15m
WITH (timescaledb.continuous) AS
SELECT
    time_bucket(INTERVAL '15 minutes', ts) AS bucket,
    building_id,
    neighborhood_block,
    sensor_type,
    AVG(value) AS avg_value,
    MIN(value) AS min_value,
    MAX(value) AS max_value,
    COUNT(*) AS sample_count
FROM building_telemetry
GROUP BY bucket, building_id, neighborhood_block, sensor_type
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS building_telemetry_1h
WITH (timescaledb.continuous) AS
SELECT
    time_bucket(INTERVAL '1 hour', ts) AS bucket,
    building_id,
    neighborhood_block,
    sensor_type,
    AVG(value) AS avg_value,
    MIN(value) AS min_value,
    MAX(value) AS max_value,
    COUNT(*) AS sample_count
FROM building_telemetry
GROUP BY bucket, building_id, neighborhood_block, sensor_type
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS neighborhood_telemetry_15m
WITH (timescaledb.continuous) AS
SELECT
    time_bucket(INTERVAL '15 minutes', ts) AS bucket,
    neighborhood_block,
    AVG(import_kw) AS avg_import_kw,
    AVG(export_kw) AS avg_export_kw,
    MAX(import_kw) AS max_import_kw,
    MAX(export_kw) AS max_export_kw,
    AVG(voltage_v) AS avg_voltage_v,
    AVG(frequency_hz) AS avg_frequency_hz,
    AVG(power_factor) AS avg_power_factor,
    COUNT(*) AS sample_count
FROM neighborhood_telemetry
GROUP BY bucket, neighborhood_block
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS neighborhood_telemetry_1h
WITH (timescaledb.continuous) AS
SELECT
    time_bucket(INTERVAL '1 hour', ts) AS bucket,
    neighborhood_block,
    AVG(import_kw) AS avg_import_kw,
    AVG(export_kw) AS avg_export_kw,
    MAX(import_kw) AS max_import_kw,
    MAX(export_kw) AS max_export_kw,
    AVG(voltage_v) AS avg_voltage_v,
    AVG(frequency_hz) AS avg_frequency_hz,
    AVG(power_factor) AS avg_power_factor,
    COUNT(*) AS sample_count
FROM neighborhood_telemetry
GROUP BY bucket, neighborhood_block
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS inverter_status_15m
WITH (timescaledb.continuous) AS
SELECT
    time_bucket(INTERVAL '15 minutes', ts) AS bucket,
    building_id,
    inverter_id,
    AVG(dc_power_kw) AS avg_dc_power_kw,
    AVG(ac_power_kw) AS avg_ac_power_kw,
    AVG(efficiency) AS avg_efficiency,
    AVG(temperature_c) AS avg_temperature_c,
    MAX(temperature_c) AS max_temperature_c,
    COUNT(*) AS sample_count
FROM inverter_status
GROUP BY bucket, building_id, inverter_id
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS inverter_status_1h
WITH (timescaledb.continuous) AS
SELECT
    time_bucket(INTERVAL '1 hour', ts) AS bucket,
    building_id,
    inverter_id,
    AVG(dc_power_kw) AS avg_dc_power_kw,
    AVG(ac_power_kw) AS avg_ac_power_kw,
    AVG(efficiency) AS avg_efficiency,
    AVG(temperature_c) AS avg_temperature_c,
    MAX(temperature_c) AS max_temperature_c,
    COUNT(*) AS sample_count
FROM inverter_status
GROUP BY bucket, building_id, inverter_id
WITH NO DATA;

SELECT add_continuous_aggregate_policy(
    'building_telemetry_15m',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '15 minutes',
    schedule_interval => INTERVAL '15 minutes',
    if_not_exists => TRUE
);
SELECT add_continuous_aggregate_policy(
    'building_telemetry_1h',
    start_offset => INTERVAL '12 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour',
    if_not_exists => TRUE
);
SELECT add_continuous_aggregate_policy(
    'neighborhood_telemetry_15m',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '15 minutes',
    schedule_interval => INTERVAL '15 minutes',
    if_not_exists => TRUE
);
SELECT add_continuous_aggregate_policy(
    'neighborhood_telemetry_1h',
    start_offset => INTERVAL '12 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour',
    if_not_exists => TRUE
);
SELECT add_continuous_aggregate_policy(
    'inverter_status_15m',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '15 minutes',
    schedule_interval => INTERVAL '15 minutes',
    if_not_exists => TRUE
);
SELECT add_continuous_aggregate_policy(
    'inverter_status_1h',
    start_offset => INTERVAL '12 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour',
    if_not_exists => TRUE
);
