-- Compression and retention: raw frames for 90 days, hourly rollups for 2 years.

ALTER TABLE building_telemetry SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'building_id, device_id, sensor_type',
    timescaledb.compress_orderby = 'ts DESC'
);
ALTER TABLE neighborhood_telemetry SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'neighborhood_block, meter_id',
    timescaledb.compress_orderby = 'ts DESC'
);
ALTER TABLE inverter_status SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'building_id, inverter_id',
    timescaledb.compress_orderby = 'ts DESC'
);

SELECT add_compression_policy('building_telemetry', INTERVAL '7 days', if_not_exists => TRUE);
SELECT add_compression_policy('neighborhood_telemetry', INTERVAL '7 days', if_not_exists => TRUE);
SELECT add_compression_policy('inverter_status', INTERVAL '7 days', if_not_exists => TRUE);

SELECT add_retention_policy('building_telemetry', INTERVAL '90 days', if_not_exists => TRUE);
SELECT add_retention_policy('neighborhood_telemetry', INTERVAL '90 days', if_not_exists => TRUE);
SELECT add_retention_policy('inverter_status', INTERVAL '90 days', if_not_exists => TRUE);

SELECT add_retention_policy('building_telemetry_15m', INTERVAL '180 days', if_not_exists => TRUE);
SELECT add_retention_policy('neighborhood_telemetry_15m', INTERVAL '180 days', if_not_exists => TRUE);
SELECT add_retention_policy('inverter_status_15m', INTERVAL '180 days', if_not_exists => TRUE);

SELECT add_retention_policy('building_telemetry_1h', INTERVAL '730 days', if_not_exists => TRUE);
SELECT add_retention_policy('neighborhood_telemetry_1h', INTERVAL '730 days', if_not_exists => TRUE);
SELECT add_retention_policy('inverter_status_1h', INTERVAL '730 days', if_not_exists => TRUE);
