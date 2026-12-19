from flask import Blueprint, jsonify, request

from src.models.building import Building
from src.models.database import db

building_bp = Blueprint('building', __name__)


@building_bp.route('/buildings', methods=['GET'])
def list_buildings():
    buildings = Building.query.order_by(Building.name.asc()).all()
    return jsonify({'buildings': [building.to_dict() for building in buildings]}), 200


@building_bp.route('/buildings/<int:building_id>', methods=['GET'])
def get_building(building_id):
    building = Building.query.get_or_404(building_id)
    return jsonify({'building': building.to_dict(include_details=True)}), 200


@building_bp.route('/buildings', methods=['POST'])
def create_building():
    data = request.get_json() or {}
    required = ['name', 'address', 'city', 'state', 'zip_code', 'total_floors', 'total_area_sqft', 'max_occupancy']
    missing = [field for field in required if data.get(field) in (None, '')]
    if missing:
        return jsonify({'error': f'Missing required fields: {", ".join(missing)}'}), 400

    building = Building(
        name=data['name'],
        address=data['address'],
        city=data['city'],
        state=data['state'],
        zip_code=data['zip_code'],
        country=data.get('country', 'USA'),
        total_floors=data['total_floors'],
        total_area_sqft=data['total_area_sqft'],
        max_occupancy=data['max_occupancy'],
        timezone=data.get('timezone', 'America/New_York'),
        building_config=data.get('building_config'),
    )
    db.session.add(building)
    db.session.commit()
    return jsonify({'building': building.to_dict()}), 201
