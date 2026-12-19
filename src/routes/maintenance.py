from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from src.models.maintenance import MaintenanceRequest

maintenance_bp = Blueprint('maintenance', __name__)


@maintenance_bp.route('/maintenance', methods=['GET'])
@jwt_required()
def list_maintenance():
    """List maintenance requests."""
    try:
        query = MaintenanceRequest.query
        building_id = request.args.get('building_id', type=int)
        if building_id:
            query = query.filter_by(building_id=building_id)
        requests = query.order_by(MaintenanceRequest.id.desc()).all()
        return jsonify({'requests': [item.to_dict() for item in requests]}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to list maintenance requests', 'details': str(e)}), 500


@maintenance_bp.route('/maintenance/buildings/<int:building_id>/summary', methods=['GET'])
@jwt_required()
def maintenance_summary(building_id):
    """Get maintenance summary for a building."""
    try:
        return jsonify(MaintenanceRequest.get_building_summary(building_id)), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get maintenance summary', 'details': str(e)}), 500
