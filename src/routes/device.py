from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from src.models.device import Device, DeviceType, DeviceStatus
from src.models.database import db

device_bp = Blueprint('device', __name__)


@device_bp.route('/devices', methods=['GET'])
@jwt_required()
def list_devices():
    """List devices, optionally filtered by building."""
    try:
        query = Device.query
        building_id = request.args.get('building_id', type=int)
        if building_id:
            query = query.filter_by(building_id=building_id)
        devices = query.order_by(Device.id.asc()).all()
        return jsonify({'devices': [device.to_dict() for device in devices]}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to list devices', 'details': str(e)}), 500


@device_bp.route('/devices/<int:device_id>', methods=['GET'])
@jwt_required()
def get_device(device_id):
    """Get device details."""
    try:
        device = Device.query.get_or_404(device_id)
        return jsonify({'device': device.to_dict(include_details=True)}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get device', 'details': str(e)}), 500


@device_bp.route('/devices', methods=['POST'])
@jwt_required()
def create_device():
    """Create a device record."""
    try:
        data = request.get_json() or {}
        required = ['building_id', 'device_type', 'name']
        for field in required:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        device = Device(
            building_id=data['building_id'],
            device_type=DeviceType(data['device_type']),
            name=data['name'],
            location=data.get('location'),
            floor_number=data.get('floor_number'),
            status=DeviceStatus(data.get('status', 'offline')),
            manufacturer=data.get('manufacturer'),
            model=data.get('model'),
        )
        db.session.add(device)
        db.session.commit()
        return jsonify({'message': 'Device created', 'device': device.to_dict()}), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create device', 'details': str(e)}), 500
