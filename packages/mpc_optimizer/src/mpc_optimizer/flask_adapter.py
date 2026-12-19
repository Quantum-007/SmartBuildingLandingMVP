"""JSON-friendly adapter for wiring the optimizer into a Flask backend.

The functions in this module do not import Flask. A host application can
register routes with `register_flask_routes` when Flask is installed.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from mpc_optimizer.metrics import compare_controllers, island_survival_hours, unserved_kwh
from mpc_optimizer.mpc import RecedingHorizonMPC, solve_dispatch
from mpc_optimizer.naive import simulate_naive
from mpc_optimizer.scenarios import build_scenario, island_problem
from mpc_optimizer.types import DispatchResult, MicrogridProblem, ScenarioName


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, np.ndarray):
        return value.astype(float).tolist()
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, float) and (np.isnan(value) or np.isinf(value)):
        return None
    return value


def result_to_payload(result: DispatchResult) -> dict[str, Any]:
    return _json_safe(result.as_dict())


def problem_from_payload(payload: dict[str, Any] | None) -> MicrogridProblem:
    data = payload or {}
    scenario = str(data.get("scenario", "summer_heatwave"))
    if scenario not in ("summer_heatwave", "winter_polar_vortex"):
        raise ValueError("scenario must be summer_heatwave or winter_polar_vortex")
    utility = str(data.get("utility", "pepco"))
    hours = int(data.get("hours", 24))
    mode = str(data.get("mode", "grid"))
    if mode not in ("grid", "island"):
        raise ValueError("mode must be grid or island")
    weekday = bool(data.get("weekday", True))
    five_cp = data.get("five_cp", None)
    ratchet_kw = float(data.get("ratchet_kw", 180.0))
    return build_scenario(
        scenario=scenario,  # type: ignore[arg-type]
        utility=utility,
        hours=hours,
        mode=mode,  # type: ignore[arg-type]
        weekday=weekday,
        five_cp=None if five_cp is None else bool(five_cp),
        ratchet_kw=ratchet_kw,
    )


def dispatch_from_request(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Solve MPC dispatch from a JSON-like dict and return a JSON-safe result."""
    data = payload or {}
    problem = problem_from_payload(data)
    controller = str(data.get("controller", "mpc")).lower()
    receding = bool(data.get("receding_horizon", False))
    if controller == "naive":
        result = simulate_naive(problem)
    elif receding:
        horizon_steps = int(data.get("horizon_steps", problem.n_steps))
        apply_steps = int(data.get("apply_steps", 4))
        result = RecedingHorizonMPC(horizon_steps=horizon_steps, apply_steps=apply_steps).run_closed_loop(problem)
    else:
        result = solve_dispatch(problem)
    body = result_to_payload(result)
    body["request"] = {
        "scenario": problem.name,
        "utility": problem.tariff.utility,
        "mode": problem.mode,
        "hours": problem.horizon_hours,
        "controller": controller,
        "receding_horizon": receding,
    }
    body["unserved_kwh"] = unserved_kwh(result, problem.dt_hours)
    if problem.mode == "island":
        body["island_survival_h"] = island_survival_hours(result, problem.dt_hours)
    return body


def benchmark_from_request(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = payload or {}
    scenario: ScenarioName = data.get("scenario", "summer_heatwave")  # type: ignore[assignment]
    utility = str(data.get("utility", "pepco"))
    hours = int(data.get("hours", 24))
    grid = build_scenario(scenario=scenario, utility=utility, hours=hours, mode="grid")
    island = island_problem(grid, stressed=True)
    mpc = solve_dispatch(grid)
    naive = simulate_naive(grid)
    mpc_island = solve_dispatch(island)
    naive_island = simulate_naive(island)
    report = compare_controllers(grid, mpc, naive, mpc_island=mpc_island, naive_island=naive_island)
    return _json_safe(
        {
            "report": report.as_dict(),
            "mpc": result_to_payload(mpc),
            "naive": result_to_payload(naive),
            "mpc_island": result_to_payload(mpc_island),
            "naive_island": result_to_payload(naive_island),
        }
    )


def register_flask_routes(app: Any, url_prefix: str = "/api/v1/mpc") -> None:
    """Attach `/dispatch` and `/benchmark` POST routes to a Flask app."""
    from flask import jsonify, request

    prefix = url_prefix.rstrip("/")

    @app.post(f"{prefix}/dispatch")
    def _dispatch() -> Any:
        try:
            payload = request.get_json(silent=True) or {}
            return jsonify(dispatch_from_request(payload))
        except ValueError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400

    @app.post(f"{prefix}/benchmark")
    def _benchmark() -> Any:
        try:
            payload = request.get_json(silent=True) or {}
            return jsonify(benchmark_from_request(payload))
        except ValueError as exc:
            return jsonify({"success": False, "error": str(exc)}), 400
