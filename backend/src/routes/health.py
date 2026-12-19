from flask import Blueprint, jsonify, request

from src.models.health import HealthMetric, WearableDevice

health_bp = Blueprint('health', __name__)


@health_bp.route('/health/metrics', methods=['GET'])
def list_health_metrics():
    query = HealthMetric.query
    user_id = request.args.get('user_id', type=int)
    if user_id:
        query = query.filter_by(user_id=user_id)
    metrics = query.order_by(HealthMetric.recorded_at.desc()).limit(200).all()
    return jsonify({'metrics': [metric.to_dict() for metric in metrics]}), 200


@health_bp.route('/health/wearables', methods=['GET'])
def list_wearables():
    query = WearableDevice.query
    user_id = request.args.get('user_id', type=int)
    if user_id:
        query = query.filter_by(user_id=user_id)
    devices = query.all()
    return jsonify({'wearables': [device.to_dict() for device in devices]}), 200
