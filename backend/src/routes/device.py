from flask import Blueprint, jsonify, request

from src.models.device import Device, DeviceStatus, DeviceType

device_bp = Blueprint('device', __name__)


@device_bp.route('/devices', methods=['GET'])
def list_devices():
    query = Device.query
    building_id = request.args.get('building_id', type=int)
    if building_id:
        query = query.filter_by(building_id=building_id)
    devices = query.order_by(Device.name.asc()).all()
    return jsonify({'devices': [device.to_dict() for device in devices]}), 200


@device_bp.route('/devices/<int:device_id>', methods=['GET'])
def get_device(device_id):
    device = Device.query.get_or_404(device_id)
    return jsonify({'device': device.to_dict(include_details=True)}), 200


@device_bp.route('/devices/<int:device_id>/command', methods=['POST'])
def send_device_command(device_id):
    device = Device.query.get_or_404(device_id)
    data = request.get_json() or {}
    command = data.get('command')
    if not command:
        return jsonify({'error': 'command is required'}), 400
    result = device.send_command(command, data.get('parameters') or {})
    status = 200 if result.get('success') else 400
    return jsonify(result), status


@device_bp.route('/devices/meta', methods=['GET'])
def device_meta():
    return jsonify({
        'types': [item.value for item in DeviceType],
        'statuses': [item.value for item in DeviceStatus],
    }), 200
