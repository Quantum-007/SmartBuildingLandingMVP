import json

from feeder_twin.montecarlo import run_monte_carlo
from feeder_twin.simulator import FeederTwin


def test_monte_carlo_reproducible_with_fixed_seed():
    a = run_monte_carlo(trials=6, hours=8, seed=42, season="summer_heatwave")
    b = run_monte_carlo(trials=6, hours=8, seed=42, season="summer_heatwave")
    assert json.dumps(a.to_dict(), sort_keys=True) == json.dumps(b.to_dict(), sort_keys=True)


def test_monte_carlo_changes_with_seed():
    a = run_monte_carlo(trials=6, hours=8, seed=42, season="winter_freeze")
    b = run_monte_carlo(trials=6, hours=8, seed=99, season="winter_freeze")
    assert a.to_dict() != b.to_dict()


def test_monte_carlo_report_contains_required_metrics():
    report = run_monte_carlo(trials=4, hours=6, seed=7, season="shoulder")
    payload = report.to_dict()
    for block in ("baseline", "twin"):
        metrics = payload[block]
        assert "saidi_minutes" in metrics
        assert "saifi" in metrics
        assert "voltage_violation_rate" in metrics
        assert "unserved_energy_kwh" in metrics
        assert "critical_node_uptime_pct" in metrics
    assert "saidi_improvement_pct" in payload
    assert "saifi_improvement_pct" in payload
    assert len(payload["trial_records"]) == 4
    # Islanding should not worsen unserved energy versus a dark feeder.
    assert report.twin.unserved_energy_kwh <= report.baseline.unserved_energy_kwh + 1e-6


def test_day_study_power_balance():
    twin = FeederTwin()
    study = twin.run_day(season="shoulder", hours=6, seed=11)
    assert study.hours
    assert all(h.kcl_kw < 1e-2 for h in study.hours)
    assert twin.network.n_customers() >= 24
