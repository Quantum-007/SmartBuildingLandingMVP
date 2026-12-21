from flask import Blueprint, current_app, jsonify, request

from src.services.platform_runtime import get_runtime
from src.services.roi import compute_roi

platform_bp = Blueprint("platform", __name__)


def _error(message: str, status: int = 400):
    return jsonify({"success": False, "error": message}), status


@platform_bp.route("/mpc/optimize", methods=["POST"])
def mpc_optimize():
    try:
        payload = request.get_json(silent=True) or {}
        return jsonify(get_runtime().mpc_optimize(payload)), 200
    except ValueError as exc:
        return _error(str(exc), 400)
    except Exception as exc:
        return _error(f"MPC optimize failed: {exc}", 500)


@platform_bp.route("/mpc/benchmark", methods=["GET"])
def mpc_benchmark():
    try:
        payload = {
            "scenario": request.args.get("scenario", "summer_heatwave"),
            "utility": request.args.get("utility", "pepco"),
            "hours": request.args.get("hours", 24, type=int),
        }
        return jsonify(get_runtime().mpc_benchmark(payload)), 200
    except ValueError as exc:
        return _error(str(exc), 400)
    except Exception as exc:
        return _error(f"MPC benchmark failed: {exc}", 500)


@platform_bp.route("/feeder/solve", methods=["GET"])
def feeder_solve():
    try:
        solver = request.args.get("solver", "distflow")
        hour = request.args.get("hour", 14, type=int)
        return jsonify(get_runtime().feeder_solve(solver=solver, hour=hour)), 200
    except Exception as exc:
        return _error(f"Feeder solve failed: {exc}", 500)


@platform_bp.route("/feeder/island", methods=["POST"])
def feeder_island():
    try:
        payload = request.get_json(silent=True) or {}
        return jsonify(get_runtime().feeder_island(payload)), 200
    except Exception as exc:
        return _error(f"Feeder island evaluation failed: {exc}", 500)


@platform_bp.route("/feeder/resilience", methods=["GET"])
def feeder_resilience():
    try:
        trials = request.args.get("trials", 8, type=int)
        hours = request.args.get("hours", 24, type=int)
        seed = request.args.get("seed", 42, type=int)
        return jsonify(get_runtime().feeder_resilience(trials=trials, hours=hours, seed=seed)), 200
    except Exception as exc:
        return _error(f"Feeder resilience study failed: {exc}", 500)


@platform_bp.route("/gateway/status", methods=["GET"])
def gateway_status():
    try:
        return jsonify(get_runtime().gateway_status()), 200
    except Exception as exc:
        return _error(f"Gateway status failed: {exc}", 500)


@platform_bp.route("/gateway/dispatch", methods=["POST"])
def gateway_dispatch():
    try:
        payload = request.get_json(silent=True) or {}
        return jsonify(get_runtime().gateway_dispatch(payload)), 200
    except Exception as exc:
        return _error(f"Gateway dispatch failed: {exc}", 500)


@platform_bp.route("/gateway/openadr-event", methods=["POST"])
def gateway_openadr_event():
    try:
        payload = request.get_json(silent=True) or {}
        return jsonify(get_runtime().gateway_openadr_event(payload)), 200
    except Exception as exc:
        return _error(f"OpenADR event failed: {exc}", 500)


@platform_bp.route("/platform/step", methods=["POST"])
def platform_step():
    try:
        payload = request.get_json(silent=True) or {}
        secret = current_app.config.get("SECRET_KEY")
        return jsonify(get_runtime().closed_loop_step(payload, secret=secret)), 200
    except Exception as exc:
        return _error(f"Closed-loop step failed: {exc}", 500)


@platform_bp.route("/platform/roi", methods=["GET", "POST"])
def platform_roi():
    try:
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
        else:
            payload = {
                "utility": request.args.get("utility", "pepco"),
                "building_sqft": request.args.get("building_sqft", type=float),
                "solar_kw": request.args.get("solar_kw", type=float),
                "battery_kwh": request.args.get("battery_kwh", type=float),
                "homes": request.args.get("homes", type=int),
            }
        return jsonify(compute_roi(payload)), 200
    except ValueError as exc:
        return _error(str(exc), 400)
    except Exception as exc:
        return _error(f"ROI calculation failed: {exc}", 500)
