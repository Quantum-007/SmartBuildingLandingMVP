from flask import Blueprint, jsonify, request

from src.models.energy import EnergyConsumption, EnergyProduction

energy_bp = Blueprint('energy', __name__)


@energy_bp.route('/energy/consumption', methods=['GET'])
def list_consumption():
    query = EnergyConsumption.query
    building_id = request.args.get('building_id', type=int)
    if building_id:
        query = query.filter_by(building_id=building_id)
    records = query.order_by(EnergyConsumption.recorded_at.desc()).limit(200).all()
    return jsonify({'consumption': [record.to_dict() for record in records]}), 200


@energy_bp.route('/energy/production', methods=['GET'])
def list_production():
    query = EnergyProduction.query
    building_id = request.args.get('building_id', type=int)
    if building_id:
        query = query.filter_by(building_id=building_id)
    records = query.order_by(EnergyProduction.recorded_at.desc()).limit(200).all()
    return jsonify({'production': [record.to_dict() for record in records]}), 200
