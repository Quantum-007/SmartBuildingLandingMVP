from __future__ import annotations

from flask import Flask

from mpc_optimizer.cli import main
from mpc_optimizer.flask_adapter import dispatch_from_request, register_flask_routes


def test_dispatch_adapter_returns_json_safe_payload():
    payload = dispatch_from_request({"scenario": "summer_heatwave", "utility": "bge", "hours": 24})
    assert payload["success"] is True
    assert "trajectory" in payload
    assert isinstance(payload["trajectory"]["soc"], list)
    assert payload["peak_import_kw"] >= 0.0


def test_flask_routes_dispatch_and_reject_bad_scenario():
    app = Flask(__name__)
    register_flask_routes(app)
    client = app.test_client()
    ok = client.post("/api/v1/mpc/dispatch", json={"scenario": "winter_polar_vortex", "utility": "delmarva"})
    assert ok.status_code == 200
    assert ok.get_json()["success"] is True
    bad = client.post("/api/v1/mpc/dispatch", json={"scenario": "monsoon"})
    assert bad.status_code == 400


def test_cli_solve_and_tariffs(capsys):
    assert main(["tariffs"]) == 0
    out = capsys.readouterr().out
    assert "pepco" in out
    assert main(["solve", "--scenario", "summer_heatwave", "--utility", "pepco", "--json"]) == 0
    solve_out = capsys.readouterr().out
    assert "peak_import_kw" in solve_out
