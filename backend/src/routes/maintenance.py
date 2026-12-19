from flask import Blueprint, jsonify, request

from src.models.database import db
from src.models.maintenance import MaintenanceCategory, MaintenancePriority, MaintenanceRequest, MaintenanceStatus

maintenance_bp = Blueprint('maintenance', __name__)


@maintenance_bp.route('/maintenance', methods=['GET'])
def list_requests():
    query = MaintenanceRequest.query
    building_id = request.args.get('building_id', type=int)
    status = request.args.get('status')
    if building_id:
        query = query.filter_by(building_id=building_id)
    if status:
        try:
            query = query.filter_by(status=MaintenanceStatus(status))
        except ValueError:
            return jsonify({'error': 'Invalid status'}), 400
    requests = query.order_by(MaintenanceRequest.created_at.desc()).all()
    return jsonify({'requests': [item.to_dict() for item in requests]}), 200


@maintenance_bp.route('/maintenance/<int:request_id>', methods=['GET'])
def get_request(request_id):
    item = MaintenanceRequest.query.get_or_404(request_id)
    return jsonify({'request': item.to_dict()}), 200


@maintenance_bp.route('/maintenance', methods=['POST'])
def create_request():
    data = request.get_json() or {}
    required = ['building_id', 'title', 'description', 'category']
    missing = [field for field in required if data.get(field) in (None, '')]
    if missing:
        return jsonify({'error': f'Missing required fields: {", ".join(missing)}'}), 400

    try:
        category = MaintenanceCategory(data['category'])
        priority = MaintenancePriority(data.get('priority', 'medium'))
    except ValueError:
        return jsonify({'error': 'Invalid category or priority'}), 400

    item = MaintenanceRequest(
        building_id=data['building_id'],
        device_id=data.get('device_id'),
        requested_by=data.get('requested_by'),
        title=data['title'],
        description=data['description'],
        category=category,
        priority=priority,
        location=data.get('location'),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({'request': item.to_dict()}), 201
