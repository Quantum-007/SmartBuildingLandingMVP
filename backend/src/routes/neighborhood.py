from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from datetime import datetime

from src.models.database import db
from src.models.neighborhood import (
    Neighborhood,
    NeighborhoodSimulation,
    OperatingMode,
    seed_maryland_neighborhood,
)
from src.services.maryland_rates import list_utilities, get_utility
from src.services.microgrid import (
    SCENARIO_PRESETS,
    current_status,
    dispatch_interval,
    merge_policy,
    simulate_horizon,
)

neighborhood_bp = Blueprint('neighborhood', __name__)


def _neighborhood_or_404(neighborhood_id=None):
    if neighborhood_id is None:
        neighborhood_id = request.args.get('neighborhood_id', type=int)
    if neighborhood_id:
        neighborhood = Neighborhood.query.get(neighborhood_id)
    else:
        neighborhood = Neighborhood.query.order_by(Neighborhood.id.asc()).first()
    if not neighborhood:
        neighborhood = seed_maryland_neighborhood()
    return neighborhood


def _runtime_from_neighborhood(neighborhood):
    assets = dict(neighborhood.assets or {})
    policy = dict(neighborhood.policy or {})
    policy['utility_id'] = neighborhood.utility_id or policy.get('utility_id', 'pepco')
    if neighborhood.operating_mode == OperatingMode.ISLAND:
        policy['island_mode'] = True
    neighbors = [node.to_dispatch_dict() for node in neighborhood.nodes]
    return assets, neighbors, policy


@neighborhood_bp.route('/neighborhood', methods=['GET'])
@jwt_required()
def get_neighborhood():
    """Return the Maryland host neighborhood, nodes, assets, and policy."""
    try:
        neighborhood = _neighborhood_or_404()
        return jsonify({'neighborhood': neighborhood.to_dict()}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get neighborhood', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/status', methods=['GET'])
@jwt_required()
def get_neighborhood_status():
    """Query live neighborhood power status, flows, and Maryland economics."""
    try:
        neighborhood = _neighborhood_or_404()
        assets, neighbors, policy = _runtime_from_neighborhood(neighborhood)
        timestamp = request.args.get('timestamp')
        snapshot = current_status(assets=assets, neighbors=neighbors, policy=policy, timestamp=timestamp)
        snapshot['neighborhood'] = {
            **snapshot['neighborhood'],
            'id': neighborhood.id,
            'name': neighborhood.name,
            'city': neighborhood.city,
            'county': neighborhood.county,
            'state': neighborhood.state,
        }
        snapshot['host_building_id'] = neighborhood.host_building_id
        snapshot['operating_mode_record'] = neighborhood.operating_mode.value
        return jsonify(snapshot), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get neighborhood status', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/nodes', methods=['GET'])
@jwt_required()
def get_neighborhood_nodes():
    """List neighboring Maryland homes, blocks, and critical facilities."""
    try:
        neighborhood = _neighborhood_or_404()
        return jsonify({
            'neighborhood_id': neighborhood.id,
            'nodes': [node.to_dict() for node in neighborhood.nodes],
        }), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get neighborhood nodes', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/rates', methods=['GET'])
@jwt_required()
def get_maryland_rates():
    """Return modeled Maryland utility rates, TOU periods, and net-metering rules."""
    try:
        utility_id = request.args.get('utility_id')
        if utility_id:
            payload = {'utility': get_utility(utility_id)}
        else:
            payload = {'utilities': list_utilities()}
        payload['net_metering'] = {
            'regulation': 'COMAR 20.50.10',
            'excess_generation_credit': 'commodity_or_generation_rate',
            'annual_payout_month': 'April',
            'indefinite_accrual': 'Available for Maryland IOU customers under SB 143',
            'community_solar_credit': 'CSEGS credits follow the commodity rate',
            'eligible_system_cap_kw': 2000,
        }
        return jsonify(payload), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to get Maryland rates', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/policy', methods=['GET'])
@jwt_required()
def get_dispatch_policy():
    """Get the current neighborhood dispatch and export policy."""
    try:
        neighborhood = _neighborhood_or_404()
        return jsonify({
            'neighborhood_id': neighborhood.id,
            'operating_mode': neighborhood.operating_mode.value,
            'policy': neighborhood.policy,
        }), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get dispatch policy', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/policy', methods=['PUT'])
@jwt_required()
def update_dispatch_policy():
    """Adjust dispatch, export, peak-shave, and island-reserve policy."""
    try:
        neighborhood = _neighborhood_or_404()
        data = request.get_json() or {}
        merged = merge_policy({**(neighborhood.policy or {}), **data})
        neighborhood.policy = merged
        if 'utility_id' in data and data['utility_id']:
            neighborhood.utility_id = merged['utility_id']
        if merged.get('island_mode'):
            neighborhood.operating_mode = OperatingMode.ISLAND
        elif neighborhood.operating_mode == OperatingMode.ISLAND and not merged.get('island_mode'):
            neighborhood.operating_mode = OperatingMode.GRID_CONNECTED
        db.session.commit()
        return jsonify({
            'message': 'Dispatch policy updated',
            'neighborhood_id': neighborhood.id,
            'operating_mode': neighborhood.operating_mode.value,
            'policy': neighborhood.policy,
        }), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update dispatch policy', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/dispatch', methods=['POST'])
@jwt_required()
def run_dispatch():
    """Run a single-interval dispatch against current or overridden conditions."""
    try:
        neighborhood = _neighborhood_or_404()
        assets, neighbors, policy = _runtime_from_neighborhood(neighborhood)
        data = request.get_json() or {}
        if data.get('policy'):
            policy = merge_policy({**policy, **data['policy']})
        timestamp = data.get('timestamp') or datetime.now().replace(minute=0, second=0, microsecond=0).isoformat()
        result = dispatch_interval(
            timestamp,
            assets=assets,
            neighbors=neighbors,
            policy=policy,
            scenario=data.get('scenario', 'normal_day'),
            overrides=data.get('overrides'),
        )
        if data.get('persist_battery', True):
            assets['battery_soc_kwh'] = result['battery']['soc_kwh']
            neighborhood.assets = assets
            db.session.commit()
        result['neighborhood_id'] = neighborhood.id
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to run dispatch', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/simulate', methods=['POST'])
@jwt_required()
def simulate_neighborhood():
    """Simulate a Maryland load, peak, or outage scenario over an hourly horizon."""
    try:
        neighborhood = _neighborhood_or_404()
        assets, neighbors, policy = _runtime_from_neighborhood(neighborhood)
        data = request.get_json() or {}
        scenario = data.get('scenario', 'normal_day')
        if scenario not in SCENARIO_PRESETS:
            return jsonify({
                'error': 'Unknown scenario',
                'supported_scenarios': sorted(SCENARIO_PRESETS.keys()),
            }), 400
        if data.get('policy'):
            policy = merge_policy({**policy, **data['policy']})
        hours = data.get('hours', 24)
        start = data.get('start') or datetime.now().replace(minute=0, second=0, microsecond=0).isoformat()
        result = simulate_horizon(
            start,
            hours=hours,
            assets=assets,
            neighbors=neighbors,
            policy=policy,
            scenario=scenario,
            overrides=data.get('overrides'),
        )
        record = NeighborhoodSimulation(
            neighborhood_id=neighborhood.id,
            scenario=scenario,
            hours=int(hours),
            started_at=datetime.utcnow(),
            request_payload=data,
            result_totals=result['totals'],
            result_intervals=result['intervals'],
        )
        db.session.add(record)
        if data.get('apply_outage_mode') and scenario in ('utility_outage', 'island_mode'):
            neighborhood.operating_mode = OperatingMode.OUTAGE if scenario == 'utility_outage' else OperatingMode.ISLAND
            policy = dict(neighborhood.policy or {})
            policy['island_mode'] = True
            neighborhood.policy = policy
        db.session.commit()
        result['simulation_id'] = record.id
        result['neighborhood_id'] = neighborhood.id
        result['scenario_description'] = SCENARIO_PRESETS[scenario]['description']
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to simulate neighborhood scenario', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/simulations', methods=['GET'])
@jwt_required()
def list_simulations():
    """List stored Maryland neighborhood simulations."""
    try:
        neighborhood = _neighborhood_or_404()
        records = NeighborhoodSimulation.query.filter_by(
            neighborhood_id=neighborhood.id
        ).order_by(NeighborhoodSimulation.id.desc()).limit(50).all()
        return jsonify({
            'neighborhood_id': neighborhood.id,
            'simulations': [record.to_dict() for record in records],
        }), 200
    except Exception as e:
        return jsonify({'error': 'Failed to list simulations', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/simulations/<int:simulation_id>', methods=['GET'])
@jwt_required()
def get_simulation(simulation_id):
    """Get one stored simulation, including hourly intervals."""
    try:
        record = NeighborhoodSimulation.query.get(simulation_id)
        if not record:
            return jsonify({'error': 'Simulation not found'}), 404
        return jsonify({'simulation': record.to_dict(include_intervals=True)}), 200
    except Exception as e:
        return jsonify({'error': 'Failed to get simulation', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/savings', methods=['GET'])
@jwt_required()
def get_community_savings():
    """Estimate Maryland community energy savings versus all-grid baseline."""
    try:
        neighborhood = _neighborhood_or_404()
        assets, neighbors, policy = _runtime_from_neighborhood(neighborhood)
        hours = request.args.get('hours', 24, type=int)
        scenario = request.args.get('scenario', 'normal_day')
        start = request.args.get('start') or datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        result = simulate_horizon(
            start,
            hours=hours,
            assets=assets,
            neighbors=neighbors,
            policy=policy,
            scenario=scenario,
        )
        totals = result['totals']
        return jsonify({
            'neighborhood_id': neighborhood.id,
            'utility_id': neighborhood.utility_id,
            'scenario': scenario,
            'hours': hours,
            'community_savings_usd': totals['community_savings_usd'],
            'neighbor_savings_usd': totals['neighbor_savings_usd'],
            'net_metering_credit_usd': totals['net_metering_credit_usd'],
            'community_export_revenue_usd': totals['community_export_revenue_usd'],
            'host_net_cost_usd': totals['host_net_cost_usd'],
            'neighbor_export_kwh': totals['neighbor_export_kwh'],
            'grid_export_kwh': totals['grid_export_kwh'],
            'grid_import_kwh': totals['grid_import_kwh'],
            'estimated_demand_charge_usd': totals['estimated_demand_charge_usd'],
            'resilience': totals['resilience'],
        }), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to compute community savings', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/outage', methods=['POST'])
@jwt_required()
def set_outage_mode():
    """Enter or exit utility outage / island-mode resilience operation."""
    try:
        neighborhood = _neighborhood_or_404()
        data = request.get_json() or {}
        enable = bool(data.get('outage', True))
        policy = dict(neighborhood.policy or {})
        if enable:
            neighborhood.operating_mode = OperatingMode.OUTAGE
            policy['island_mode'] = True
        else:
            neighborhood.operating_mode = OperatingMode.GRID_CONNECTED
            policy['island_mode'] = False
        neighborhood.policy = merge_policy(policy)
        db.session.commit()

        assets, neighbors, runtime_policy = _runtime_from_neighborhood(neighborhood)
        snapshot = dispatch_interval(
            data.get('timestamp') or datetime.now().replace(minute=0, second=0, microsecond=0).isoformat(),
            assets=assets,
            neighbors=neighbors,
            policy=runtime_policy,
            scenario='utility_outage' if enable else 'normal_day',
        )
        return jsonify({
            'message': 'Outage mode enabled' if enable else 'Grid-connected mode restored',
            'neighborhood_id': neighborhood.id,
            'operating_mode': neighborhood.operating_mode.value,
            'status': snapshot,
        }), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update outage mode', 'details': str(e)}), 500


@neighborhood_bp.route('/neighborhood/scenarios', methods=['GET'])
@jwt_required()
def list_scenarios():
    """List supported Maryland load and outage simulation scenarios."""
    return jsonify({
        'scenarios': [
            {'id': key, 'description': value['description']}
            for key, value in SCENARIO_PRESETS.items()
        ]
    }), 200
