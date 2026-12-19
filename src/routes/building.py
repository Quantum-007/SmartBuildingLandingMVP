from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from src.models.building import Building
from src.models.database import db

building_bp = Blueprint('building', __name__)


@building_bp.route('/buildings', methods=['GET'])
@jwt_required()
def list_buildings():
    """List buildings."""
    try:
        buildings = Building.query.order_by(Building.id.asc()).all()
        return jsonify({'buildings': [building.to_dict() for building in buildings]}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to list buildings', 'details': str(e)}), 500


@building_bp.route('/buildings/<int:building_id>', methods=['GET'])
@jwt_required()
def get_building(building_id):
    """Get building details, including energy and microgrid status."""
    try:
        building = Building.query.get_or_404(building_id)
        return jsonify({'building': building.to_dict(include_details=True)}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get building', 'details': str(e)}), 500


@building_bp.route('/buildings', methods=['POST'])
@jwt_required()
def create_building():
    """Create a building record."""
    try:
        data = request.get_json() or {}
        required = ['name', 'address', 'city', 'state', 'zip_code', 'total_floors', 'total_area_sqft', 'max_occupancy']
        for field in required:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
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
        return jsonify({'message': 'Building created', 'building': building.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create building', 'details': str(e)}), 500
