from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from datetime import datetime

from src.models.building import Building
from src.models.energy import EnergyConsumption, EnergyProduction, BatteryStatus, EnergySource, ProductionSource
from src.models.database import db

energy_bp = Blueprint('energy', __name__)


def _parse_date(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace('Z', '+00:00')).replace(tzinfo=None)


@energy_bp.route('/energy/buildings/<int:building_id>/consumption', methods=['GET'])
@jwt_required()
def get_building_consumption(building_id):
    """Get aggregated energy consumption for a building."""
    try:
        Building.query.get_or_404(building_id)
        granularity = request.args.get('granularity', 'hourly')
        start_date = _parse_date(request.args.get('start_date'))
        end_date = _parse_date(request.args.get('end_date'))
        try:
            data = EnergyConsumption.get_building_consumption(
                building_id, start_date=start_date, end_date=end_date, granularity=granularity
            )
        except Exception:
            # SQLite has no date_trunc; fall back to raw records.
            query = EnergyConsumption.query.filter_by(building_id=building_id)
            if start_date:
                query = query.filter(EnergyConsumption.recorded_at >= start_date)
            if end_date:
                query = query.filter(EnergyConsumption.recorded_at <= end_date)
            data = [row.to_dict() for row in query.order_by(EnergyConsumption.recorded_at.asc()).all()]
        return jsonify({'building_id': building_id, 'consumption': data}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get consumption', 'details': str(e)}), 500


@energy_bp.route('/energy/buildings/<int:building_id>/production', methods=['GET'])
@jwt_required()
def get_building_production(building_id):
    """Get aggregated energy production for a building."""
    try:
        Building.query.get_or_404(building_id)
        granularity = request.args.get('granularity', 'hourly')
        start_date = _parse_date(request.args.get('start_date'))
        end_date = _parse_date(request.args.get('end_date'))
        try:
            data = EnergyProduction.get_building_production(
                building_id, start_date=start_date, end_date=end_date, granularity=granularity
            )
        except Exception:
            query = EnergyProduction.query.filter_by(building_id=building_id)
            if start_date:
                query = query.filter(EnergyProduction.recorded_at >= start_date)
            if end_date:
                query = query.filter(EnergyProduction.recorded_at <= end_date)
            data = [row.to_dict() for row in query.order_by(EnergyProduction.recorded_at.asc()).all()]
        mix = EnergyProduction.get_building_generation_mix(building_id, start_date, end_date)
        return jsonify({'building_id': building_id, 'production': data, 'generation_mix': mix}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get production', 'details': str(e)}), 500


@energy_bp.route('/energy/buildings/<int:building_id>/summary', methods=['GET'])
@jwt_required()
def get_building_energy_summary(building_id):
    """Get current-month consumption, production, and battery summary."""
    try:
        building = Building.query.get_or_404(building_id)
        return jsonify({
            'building_id': building_id,
            'consumption': EnergyConsumption.get_current_month_summary(building_id),
            'production': EnergyProduction.get_current_month_summary(building_id),
            'generation_mix': EnergyProduction.get_building_generation_mix(building_id),
            'battery': BatteryStatus.get_building_battery_summary(building_id),
            'energy_status': building.get_energy_status(),
            'microgrid_status': building.get_microgrid_status(),
        }), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get energy summary', 'details': str(e)}), 500


@energy_bp.route('/energy/buildings/<int:building_id>/battery', methods=['GET'])
@jwt_required()
def get_building_battery(building_id):
    """Get battery status summary for a building."""
    try:
        Building.query.get_or_404(building_id)
        return jsonify(BatteryStatus.get_building_battery_summary(building_id)), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get battery status', 'details': str(e)}), 500


@energy_bp.route('/energy/consumption', methods=['POST'])
@jwt_required()
def record_consumption():
    """Record a building or device consumption interval."""
    try:
        data = request.get_json() or {}
        required = ['building_id', 'energy_source', 'consumption_kwh', 'recorded_at']
        for field in required:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        record = EnergyConsumption(
            building_id=data['building_id'],
            device_id=data.get('device_id'),
            energy_source=EnergySource(data['energy_source']),
            consumption_kwh=data['consumption_kwh'],
            cost_usd=data.get('cost_usd'),
            recorded_at=_parse_date(data['recorded_at']),
        )
        db.session.add(record)
        db.session.commit()
        return jsonify({'message': 'Consumption recorded', 'record': record.to_dict()}), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to record consumption', 'details': str(e)}), 500


@energy_bp.route('/energy/production', methods=['POST'])
@jwt_required()
def record_production():
    """Record solar, CHP, or generator production."""
    try:
        data = request.get_json() or {}
        required = ['building_id', 'production_source', 'production_kwh', 'recorded_at']
        for field in required:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        record = EnergyProduction(
            building_id=data['building_id'],
            device_id=data.get('device_id'),
            production_source=ProductionSource(data['production_source']),
            production_kwh=data['production_kwh'],
            efficiency_percentage=data.get('efficiency_percentage'),
            weather_conditions=data.get('weather_conditions'),
            recorded_at=_parse_date(data['recorded_at']),
        )
        db.session.add(record)
        db.session.commit()
        return jsonify({'message': 'Production recorded', 'record': record.to_dict()}), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to record production', 'details': str(e)}), 500
