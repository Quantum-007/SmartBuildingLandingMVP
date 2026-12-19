from pathlib import Path

import pglast
import pytest
import sqlparse

REPO_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS = REPO_ROOT / "infra" / "migrations"


def _migration_files() -> list[Path]:
    files = sorted(MIGRATIONS.glob("*.sql"))
    assert files, f"no SQL migrations found in {MIGRATIONS}"
    return files


def _combined_sql() -> str:
    return "\n".join(path.read_text() for path in _migration_files())


def test_migration_files_are_ordered_and_non_empty():
    files = _migration_files()
    names = [path.name for path in files]
    assert names == sorted(names)
    for path in files:
        text = path.read_text().strip()
        assert text, f"{path.name} is empty"
        assert path.name[:3].isdigit(), f"{path.name} must start with a numeric prefix"


@pytest.mark.parametrize("path", _migration_files() if MIGRATIONS.exists() else [])
def test_migration_sql_parses_with_postgres_parser(path: Path):
    sql = path.read_text()
    statements = pglast.parse_sql(sql)
    assert statements, f"{path.name} produced no parsed statements"
    split = [stmt.strip() for stmt in sqlparse.split(sql) if stmt.strip()]
    assert split, f"{path.name} produced no sqlparse statements"


def test_required_timescale_objects_exist():
    sql = " ".join(_combined_sql().lower().split())
    required = [
        "create extension if not exists timescaledb",
        "create_hypertable( 'building_telemetry'",
        "create_hypertable( 'neighborhood_telemetry'",
        "create_hypertable( 'inverter_status'",
        "building_telemetry_15m",
        "building_telemetry_1h",
        "neighborhood_telemetry_15m",
        "neighborhood_telemetry_1h",
        "inverter_status_15m",
        "inverter_status_1h",
        "add_continuous_aggregate_policy",
        "add_retention_policy",
        "dispatch_audit_log",
        "alert_history",
        "create_hypertable( 'dispatch_audit_log'",
        "create_hypertable( 'alert_history'",
    ]
    missing = [item for item in required if item not in sql]
    assert not missing, f"migrations missing required objects: {missing}"


def test_continuous_aggregates_use_time_bucket():
    sql = " ".join(_combined_sql().lower().split())
    assert "timescaledb.continuous" in sql
    assert "time_bucket(interval '15 minutes'" in sql
    assert "time_bucket(interval '1 hour'" in sql
    assert "with no data" in sql
