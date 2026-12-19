from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from src.models.health import HealthMetric, WearableDevice

health_bp = Blueprint('health', __name__)


@health_bp.route('/health/metrics', methods=['GET'])
@jwt_required()
def list_health_metrics():
    """List stored health metrics."""
    try:
        metrics = HealthMetric.query.order_by(HealthMetric.recorded_at.desc()).limit(100).all()
        return jsonify({'metrics': [metric.to_dict() for metric in metrics]}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to list health metrics', 'details': str(e)}), 500


@health_bp.route('/health/wearables', methods=['GET'])
@jwt_required()
def list_wearables():
    """List wearable devices."""
    try:
        devices = WearableDevice.query.all()
        return jsonify({'wearables': [device.to_dict() for device in devices]}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to list wearables', 'details': str(e)}), 500
