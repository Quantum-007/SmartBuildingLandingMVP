-- Dispatch audit log and alert history hypertables.

CREATE TABLE IF NOT EXISTS dispatch_audit_log (
    ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    dispatch_id UUID NOT NULL DEFAULT gen_random_uuid(),
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    neighborhood_block TEXT,
    building_id TEXT,
    requested_kw DOUBLE PRECISION,
    reason TEXT,
    correlation_id UUID,
    result TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb
);

SELECT create_hypertable(
    'dispatch_audit_log',
    'ts',
    chunk_time_interval => INTERVAL '7 days',
    if_not_exists => TRUE
);

CREATE INDEX IF NOT EXISTS dispatch_audit_log_target_ts_idx
    ON dispatch_audit_log (target_type, target_id, ts DESC);
CREATE INDEX IF NOT EXISTS dispatch_audit_log_block_ts_idx
    ON dispatch_audit_log (neighborhood_block, ts DESC);
CREATE INDEX IF NOT EXISTS dispatch_audit_log_building_ts_idx
    ON dispatch_audit_log (building_id, ts DESC);
CREATE INDEX IF NOT EXISTS dispatch_audit_log_result_ts_idx
    ON dispatch_audit_log (result, ts DESC);

CREATE TABLE IF NOT EXISTS alert_history (
    ts TIMESTAMPTZ NOT NULL,
    alert_id UUID NOT NULL DEFAULT gen_random_uuid(),
    severity TEXT NOT NULL,
    source_frame_type TEXT NOT NULL,
    building_id TEXT,
    neighborhood_block TEXT,
    device_id TEXT,
    code TEXT NOT NULL,
    message TEXT NOT NULL,
    acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
    acknowledged_at TIMESTAMPTZ,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb
);

SELECT create_hypertable(
    'alert_history',
    'ts',
    chunk_time_interval => INTERVAL '7 days',
    if_not_exists => TRUE
);

CREATE INDEX IF NOT EXISTS alert_history_severity_ts_idx
    ON alert_history (severity, ts DESC);
CREATE INDEX IF NOT EXISTS alert_history_building_ts_idx
    ON alert_history (building_id, ts DESC);
CREATE INDEX IF NOT EXISTS alert_history_block_ts_idx
    ON alert_history (neighborhood_block, ts DESC);
CREATE INDEX IF NOT EXISTS alert_history_ack_ts_idx
    ON alert_history (acknowledged, ts DESC);

SELECT add_retention_policy('dispatch_audit_log', INTERVAL '730 days', if_not_exists => TRUE);
SELECT add_retention_policy('alert_history', INTERVAL '365 days', if_not_exists => TRUE);
