"""Maryland neighborhood microgrid dispatch, islanding, and savings engine."""

from copy import deepcopy
from datetime import datetime, timedelta
from math import sin, pi

from src.services.maryland_rates import (
    DEFAULT_COMMUNITY_SHARE_USD_PER_KWH,
    MARYLAND_NET_METERING_CAP_KW,
    baseline_grid_cost,
    demand_charge_rate,
    get_utility,
    parse_timestamp,
    price_interval,
    retail_rate,
    season_for,
    tou_period,
)


DEFAULT_POLICY = {
    'export_to_neighbors': True,
    'export_to_grid': True,
    'max_export_kw': 350.0,
    'max_neighbor_export_kw': 220.0,
    'community_share_rate_usd_per_kwh': DEFAULT_COMMUNITY_SHARE_USD_PER_KWH,
    'peak_shave_enabled': True,
    'peak_shave_threshold_kw': 180.0,
    'prefer_chp_on_peak': True,
    'battery_reserve_pct': 20.0,
    'island_reserve_pct': 35.0,
    'battery_charge_target_pct': 80.0,
    'island_mode': False,
    'serve_critical_neighbors_first': True,
    'net_metering_accrual': 'annual_payout',  # annual_payout | indefinite_accrual
    'utility_id': 'pepco',
}

DEFAULT_ASSETS = {
    'solar_capacity_kw': 450.0,
    'chp_capacity_kw': 200.0,
    'chp_available': True,
    'battery_capacity_kwh': 800.0,
    'battery_max_kw': 250.0,
    'battery_soc_kwh': 560.0,
    'battery_round_trip_efficiency': 0.90,
    'building_base_load_kw': 210.0,
    'building_critical_load_kw': 95.0,
}

# Surrounding Bethesda / Montgomery County neighborhood served by the host building.
DEFAULT_NEIGHBORS = [
    {
        'id': 'clinic',
        'name': 'Bradley Boulevard Clinic',
        'block': 'Bradley Hills',
        'kind': 'critical_facility',
        'homes': 0,
        'priority': 1,
        'critical': True,
        'base_load_kw': 28.0,
    },
    {
        'id': 'community_center',
        'name': 'Bethesda Community Center',
        'block': 'Woodmont',
        'kind': 'community',
        'homes': 0,
        'priority': 2,
        'critical': True,
        'base_load_kw': 18.0,
    },
    {
        'id': 'elm_street',
        'name': 'Elm Street Homes',
        'block': 'Elm Street',
        'kind': 'residential_block',
        'homes': 12,
        'priority': 3,
        'critical': False,
        'base_load_kw': 22.0,
    },
    {
        'id': 'maple_court',
        'name': 'Maple Court Homes',
        'block': 'Maple Court',
        'kind': 'residential_block',
        'homes': 8,
        'priority': 4,
        'critical': False,
        'base_load_kw': 15.0,
    },
    {
        'id': 'cedar_block',
        'name': 'Cedar Lane Block',
        'block': 'Cedar Lane',
        'kind': 'residential_block',
        'homes': 10,
        'priority': 5,
        'critical': False,
        'base_load_kw': 19.0,
    },
    {
        'id': 'school_annex',
        'name': 'Wood Acres School Annex',
        'block': 'Wood Acres',
        'kind': 'school',
        'homes': 0,
        'priority': 6,
        'critical': False,
        'base_load_kw': 16.0,
    },
]


SCENARIO_PRESETS = {
    'normal_day': {
        'description': 'Grid-connected weekday with typical Maryland solar and mixed building/neighborhood load.',
        'grid_available': True,
        'solar_factor': 1.0,
        'load_factor': 1.0,
        'force_island': False,
    },
    'summer_peak': {
        'description': 'Hot Maryland summer afternoon with elevated cooling load and Pepco/BGE on-peak pricing.',
        'grid_available': True,
        'solar_factor': 1.05,
        'load_factor': 1.35,
        'force_island': False,
        'month': 7,
        'hour': 16,
    },
    'winter_peak': {
        'description': 'Maryland winter morning/evening peak with lower solar output and heating load.',
        'grid_available': True,
        'solar_factor': 0.55,
        'load_factor': 1.25,
        'force_island': False,
        'month': 1,
        'hour': 18,
    },
    'cloudy_low_solar': {
        'description': 'Overcast Chesapeake day with reduced PV output.',
        'grid_available': True,
        'solar_factor': 0.28,
        'load_factor': 1.0,
        'force_island': False,
    },
    'utility_outage': {
        'description': 'Pepco feeder outage. Microgrid islands and serves host plus priority neighbors.',
        'grid_available': False,
        'solar_factor': 0.85,
        'load_factor': 1.0,
        'force_island': True,
    },
    'island_mode': {
        'description': 'Intentional island / resilience drill with utility disconnected.',
        'grid_available': False,
        'solar_factor': 0.9,
        'load_factor': 0.95,
        'force_island': True,
    },
    'high_neighborhood_demand': {
        'description': 'Evening neighborhood peak while the host still has battery and CHP headroom to share.',
        'grid_available': True,
        'solar_factor': 0.15,
        'load_factor': 1.15,
        'neighborhood_load_factor': 1.55,
        'force_island': False,
        'hour': 19,
    },
}


def merge_policy(overrides=None):
    policy = deepcopy(DEFAULT_POLICY)
    if overrides:
        for key, value in overrides.items():
            if key in policy and value is not None:
                policy[key] = value
    _validate_policy(policy)
    return policy


def _validate_policy(policy):
    if policy['max_export_kw'] < 0 or policy['max_neighbor_export_kw'] < 0:
        raise ValueError('Export limits must be non-negative')
    if not 0 <= policy['battery_reserve_pct'] <= 90:
        raise ValueError('battery_reserve_pct must be between 0 and 90')
    if not 0 <= policy['island_reserve_pct'] <= 95:
        raise ValueError('island_reserve_pct must be between 0 and 95')
    if not 0 <= policy['battery_charge_target_pct'] <= 100:
        raise ValueError('battery_charge_target_pct must be between 0 and 100')
    if policy['community_share_rate_usd_per_kwh'] < 0:
        raise ValueError('community_share_rate_usd_per_kwh must be non-negative')
    if policy['net_metering_accrual'] not in ('annual_payout', 'indefinite_accrual', 'monthly_cooperative'):
        raise ValueError('Invalid net_metering_accrual')
    get_utility(policy['utility_id'])
    if policy['max_export_kw'] > MARYLAND_NET_METERING_CAP_KW:
        raise ValueError(
            f'max_export_kw exceeds the Maryland net-metering cap of {MARYLAND_NET_METERING_CAP_KW} kW'
        )


def solar_output_kw(dt, capacity_kw, solar_factor=1.0):
    """Simple Maryland diurnal PV curve. Night hours produce zero."""
    hour = dt.hour + dt.minute / 60.0
    if hour < 6 or hour > 20:
        return 0.0
    # Peak near 13:00; seasonal amplitude handled by solar_factor.
    shape = max(0.0, sin((hour - 6) / 14.0 * pi))
    seasonal = 0.72 if season_for(dt) == 'winter' else 1.0
    return round(capacity_kw * shape * seasonal * solar_factor, 4)


def building_load_kw(dt, base_load_kw, load_factor=1.0):
    hour = dt.hour
    if 7 <= hour <= 18:
        shape = 1.15
    elif 19 <= hour <= 22:
        shape = 0.95
    else:
        shape = 0.72
    if season_for(dt) == 'summer' and 13 <= hour <= 18:
        shape += 0.18
    if season_for(dt) == 'winter' and hour in (6, 7, 8, 17, 18, 19):
        shape += 0.12
    return round(base_load_kw * shape * load_factor, 4)


def neighbor_load_kw(neighbor, dt, load_factor=1.0):
    hour = dt.hour
    kind = neighbor.get('kind', 'residential_block')
    if kind == 'residential_block':
        if 17 <= hour <= 21:
            shape = 1.45
        elif 7 <= hour <= 9:
            shape = 1.15
        elif 0 <= hour <= 5:
            shape = 0.55
        else:
            shape = 0.80
    elif kind == 'school':
        shape = 1.20 if 8 <= hour <= 16 and dt.weekday() < 5 else 0.35
    elif kind == 'critical_facility':
        shape = 1.05
    else:
        shape = 1.10 if 9 <= hour <= 20 else 0.60
    if season_for(dt) == 'summer' and 14 <= hour <= 19:
        shape += 0.12
    return round(neighbor['base_load_kw'] * shape * load_factor, 4)


def _battery_limits(assets, policy, island):
    capacity = float(assets['battery_capacity_kwh'])
    soc = min(capacity, max(0.0, float(assets['battery_soc_kwh'])))
    reserve_pct = policy['island_reserve_pct'] if island else policy['battery_reserve_pct']
    reserve_kwh = capacity * (reserve_pct / 100.0)
    max_kw = float(assets['battery_max_kw'])
    efficiency = float(assets.get('battery_round_trip_efficiency', 0.90))
    discharge_efficiency = efficiency ** 0.5
    charge_efficiency = efficiency ** 0.5
    available_kwh = max(0.0, soc - reserve_kwh)
    headroom_kwh = max(0.0, capacity - soc)
    return {
        'soc_kwh': soc,
        'capacity_kwh': capacity,
        'reserve_kwh': reserve_kwh,
        'max_kw': max_kw,
        'available_kwh': available_kwh,
        'headroom_kwh': headroom_kwh,
        'discharge_efficiency': discharge_efficiency,
        'charge_efficiency': charge_efficiency,
    }


def dispatch_interval(timestamp, assets=None, neighbors=None, policy=None, scenario=None, overrides=None):
    """Dispatch one hour of host generation against building and neighborhood load."""
    dt = parse_timestamp(timestamp)
    assets = deepcopy(assets or DEFAULT_ASSETS)
    neighbors = deepcopy(neighbors or DEFAULT_NEIGHBORS)
    policy = merge_policy(policy)
    scenario_name = scenario or 'normal_day'
    if scenario_name not in SCENARIO_PRESETS:
        raise ValueError(f'Unknown scenario: {scenario_name}')
    preset = deepcopy(SCENARIO_PRESETS[scenario_name])
    if overrides:
        preset.update({k: v for k, v in overrides.items() if v is not None})

    if 'month' in preset and dt.month != preset['month'] and not (overrides and 'timestamp' in (overrides or {})):
        dt = dt.replace(month=preset['month'])
    if 'hour' in preset and not (overrides and overrides.get('timestamp')):
        dt = dt.replace(hour=preset['hour'], minute=0, second=0, microsecond=0)

    island = bool(preset.get('force_island') or policy.get('island_mode') or not preset.get('grid_available', True))
    grid_available = bool(preset.get('grid_available', True)) and not island
    solar_factor = float(preset.get('solar_factor', 1.0))
    load_factor = float(preset.get('load_factor', 1.0))
    neighborhood_load_factor = float(preset.get('neighborhood_load_factor', load_factor))

    if overrides:
        if 'solar_kw' in overrides and overrides['solar_kw'] is not None:
            solar_kw = float(overrides['solar_kw'])
        else:
            solar_kw = solar_output_kw(dt, assets['solar_capacity_kw'], solar_factor)
        if 'building_load_kw' in overrides and overrides['building_load_kw'] is not None:
            bldg_load = float(overrides['building_load_kw'])
        else:
            bldg_load = building_load_kw(dt, assets['building_base_load_kw'], load_factor)
        if 'battery_soc_kwh' in overrides and overrides['battery_soc_kwh'] is not None:
            assets['battery_soc_kwh'] = float(overrides['battery_soc_kwh'])
        if 'grid_available' in overrides and overrides['grid_available'] is not None:
            grid_available = bool(overrides['grid_available'])
            island = not grid_available or policy.get('island_mode', False)
        neighbor_overrides = overrides.get('neighbor_loads') or {}
    else:
        solar_kw = solar_output_kw(dt, assets['solar_capacity_kw'], solar_factor)
        bldg_load = building_load_kw(dt, assets['building_base_load_kw'], load_factor)
        neighbor_overrides = {}

    utility_id = policy['utility_id']
    period = tou_period(dt, utility_id)
    on_peak = period == 'on_peak'

    chp_kw = 0.0
    chp_available = bool(assets.get('chp_available', True))
    chp_capacity = float(assets.get('chp_capacity_kw', 0.0))
    if chp_available and chp_capacity > 0:
        if island or (policy['prefer_chp_on_peak'] and on_peak) or solar_kw < bldg_load * 0.4:
            chp_kw = chp_capacity if island else min(chp_capacity, max(0.0, bldg_load - solar_kw + 40.0))
        if overrides and overrides.get('chp_kw') is not None:
            chp_kw = min(chp_capacity, max(0.0, float(overrides['chp_kw'])))

    generation_kw = solar_kw + chp_kw
    battery = _battery_limits(assets, policy, island)

    neighbor_state = []
    for neighbor in neighbors:
        if neighbor['id'] in neighbor_overrides:
            load = float(neighbor_overrides[neighbor['id']])
        else:
            load = neighbor_load_kw(neighbor, dt, neighborhood_load_factor)
        neighbor_state.append({**neighbor, 'load_kw': load, 'served_kw': 0.0, 'unserved_kw': load})

    building_critical = min(bldg_load, float(assets.get('building_critical_load_kw', bldg_load)))
    building_served = 0.0
    battery_charge_kw = 0.0
    battery_discharge_kw = 0.0
    grid_import_kw = 0.0
    grid_export_kw = 0.0
    neighbor_export_kw = 0.0
    curtailed_kw = 0.0
    peak_shave_kw = 0.0

    remaining_gen = generation_kw

    # 1. Serve host building first (critical portion, then the rest).
    serve_building = min(bldg_load, remaining_gen)
    building_served += serve_building
    remaining_gen -= serve_building
    building_unserved = bldg_load - building_served

    # 2. Peak shaving / deficit: discharge battery before importing.
    if building_unserved > 0:
        discharge_needed = building_unserved
        if policy['peak_shave_enabled'] and grid_available and on_peak:
            # Keep grid import at or below the peak-shave threshold when possible.
            allowed_import = policy['peak_shave_threshold_kw']
            discharge_needed = max(building_unserved, bldg_load - allowed_import)
            discharge_needed = min(discharge_needed, building_unserved + max(0.0, bldg_load - allowed_import))
            discharge_needed = building_unserved  # remaining building deficit
            # Additional peak shave if building is already partly served but import would exceed threshold.
        max_discharge = min(
            battery['max_kw'] - battery_discharge_kw,
            battery['available_kwh'] * battery['discharge_efficiency'],
        )
        discharge = min(building_unserved, max(0.0, max_discharge))
        if discharge > 0:
            battery_discharge_kw += discharge
            building_served += discharge
            building_unserved -= discharge
            drawn = discharge / battery['discharge_efficiency']
            battery['available_kwh'] -= drawn
            battery['soc_kwh'] -= drawn

    # Extra peak shaving: if still importing above threshold during on-peak, discharge more.
    if (
        policy['peak_shave_enabled']
        and grid_available
        and on_peak
        and building_unserved > policy['peak_shave_threshold_kw']
    ):
        extra_needed = building_unserved - policy['peak_shave_threshold_kw']
        max_discharge = min(
            battery['max_kw'] - battery_discharge_kw,
            battery['available_kwh'] * battery['discharge_efficiency'],
        )
        extra = min(extra_needed, max(0.0, max_discharge))
        if extra > 0:
            battery_discharge_kw += extra
            peak_shave_kw += extra
            building_served += extra
            building_unserved -= extra
            drawn = extra / battery['discharge_efficiency']
            battery['available_kwh'] -= drawn
            battery['soc_kwh'] -= drawn

    # 3. Charge battery toward the target SOC so evening peaks can still be shaved,
    #    while leaving midday surplus available for Maryland neighborhood sharing.
    #    In island mode, serve community load before storing surplus.
    charge_target_kwh = battery['capacity_kwh'] * (policy['battery_charge_target_pct'] / 100.0)
    if (not island) and remaining_gen > 0 and battery['soc_kwh'] < charge_target_kwh:
        target_headroom = max(0.0, charge_target_kwh - battery['soc_kwh'])
        max_charge = min(
            battery['max_kw'],
            target_headroom / battery['charge_efficiency'],
            remaining_gen,
        )
        if max_charge > 0:
            battery_charge_kw = max_charge
            remaining_gen -= max_charge
            stored = max_charge * battery['charge_efficiency']
            battery['soc_kwh'] += stored
            battery['headroom_kwh'] -= stored

    # 4. Share surplus with Maryland neighbors.
    surplus = remaining_gen
    export_budget = 0.0
    if policy['export_to_neighbors'] and surplus > 0:
        export_budget = min(surplus, policy['max_neighbor_export_kw'], policy['max_export_kw'])

    ordered = sorted(
        neighbor_state,
        key=lambda n: (0 if (policy['serve_critical_neighbors_first'] and n.get('critical')) else 1, n.get('priority', 99)),
    )
    remaining_export = export_budget
    for neighbor in ordered:
        if remaining_export <= 0:
            break
        take = min(neighbor['load_kw'], remaining_export)
        neighbor['served_kw'] = take
        neighbor['unserved_kw'] = neighbor['load_kw'] - take
        remaining_export -= take
        neighbor_export_kw += take
    surplus -= neighbor_export_kw

    # 5. Grid import / export / island shedding.
    if grid_available:
        if building_unserved > 0:
            grid_import_kw += building_unserved
            building_served += building_unserved
            building_unserved = 0.0
        # Neighbors not served by the microgrid import from the utility.
        for neighbor in neighbor_state:
            if neighbor['unserved_kw'] > 0:
                neighbor['grid_import_kw'] = neighbor['unserved_kw']
                neighbor['microgrid_kw'] = neighbor['served_kw']
                neighbor['unserved_kw'] = 0.0
            else:
                neighbor['grid_import_kw'] = 0.0
                neighbor['microgrid_kw'] = neighbor['served_kw']
        # Finish charging the battery from leftover generation after community sharing.
        if surplus > 0 and battery['headroom_kwh'] > 0:
            max_charge = min(
                battery['max_kw'] - battery_charge_kw,
                battery['headroom_kwh'] / battery['charge_efficiency'],
                surplus,
            )
            if max_charge > 0:
                battery_charge_kw += max_charge
                surplus -= max_charge
                stored = max_charge * battery['charge_efficiency']
                battery['soc_kwh'] += stored
                battery['headroom_kwh'] -= stored
        if surplus > 0 and policy['export_to_grid']:
            grid_export_kw = min(surplus, max(0.0, policy['max_export_kw'] - neighbor_export_kw))
            surplus -= grid_export_kw
        curtailed_kw = max(0.0, surplus)
    else:
        # Island: no utility import. Use remaining battery for unserved host then neighbors.
        if building_unserved > 0:
            max_discharge = min(
                battery['max_kw'] - battery_discharge_kw,
                battery['available_kwh'] * battery['discharge_efficiency'],
            )
            discharge = min(building_unserved, max(0.0, max_discharge))
            if discharge > 0:
                battery_discharge_kw += discharge
                building_served += discharge
                building_unserved -= discharge
                drawn = discharge / battery['discharge_efficiency']
                battery['available_kwh'] -= drawn
                battery['soc_kwh'] -= drawn
        # Remaining battery can support neighbors after the host is covered.
        if building_unserved <= 1e-9:
            for neighbor in ordered:
                if neighbor['unserved_kw'] <= 0:
                    continue
                max_discharge = min(
                    battery['max_kw'] - battery_discharge_kw,
                    battery['available_kwh'] * battery['discharge_efficiency'],
                    policy['max_neighbor_export_kw'] - neighbor_export_kw,
                )
                discharge = min(neighbor['unserved_kw'], max(0.0, max_discharge))
                if discharge <= 0:
                    continue
                battery_discharge_kw += discharge
                neighbor['served_kw'] += discharge
                neighbor['unserved_kw'] -= discharge
                neighbor_export_kw += discharge
                drawn = discharge / battery['discharge_efficiency']
                battery['available_kwh'] -= drawn
                battery['soc_kwh'] -= drawn
        for neighbor in neighbor_state:
            neighbor['grid_import_kw'] = 0.0
            neighbor['microgrid_kw'] = neighbor['served_kw']
        if surplus > 0 and battery['headroom_kwh'] > 0:
            max_charge = min(
                battery['max_kw'] - battery_charge_kw,
                battery['headroom_kwh'] / battery['charge_efficiency'],
                surplus,
            )
            if max_charge > 0:
                battery_charge_kw += max_charge
                surplus -= max_charge
                stored = max_charge * battery['charge_efficiency']
                battery['soc_kwh'] += stored
                battery['headroom_kwh'] -= stored
        curtailed_kw = max(0.0, surplus)

    building_unserved = max(0.0, bldg_load - building_served)
    neighborhood_load = sum(n['load_kw'] for n in neighbor_state)
    neighborhood_served = sum(n['microgrid_kw'] for n in neighbor_state)
    neighborhood_unserved = sum(n['unserved_kw'] for n in neighbor_state)
    neighborhood_grid = sum(n.get('grid_import_kw', 0.0) for n in neighbor_state)

    pricing = price_interval(
        dt,
        utility_id,
        import_kwh=grid_import_kw,
        export_kwh=grid_export_kw,
        community_export_kwh=neighbor_export_kw,
        community_import_kwh=neighborhood_served,
        rate_class='commercial',
        accrual_method=policy['net_metering_accrual'],
        community_share_rate=policy['community_share_rate_usd_per_kwh'],
    )
    baseline = baseline_grid_cost(dt, utility_id, bldg_load, neighborhood_load)
    actual_neighborhood_cost = (
        neighborhood_grid * pricing['neighbor_retail_rate_usd_per_kwh']
        + neighborhood_served * policy['community_share_rate_usd_per_kwh']
    )
    actual_total = pricing['host_net_cost_usd'] + actual_neighborhood_cost
    savings = baseline['total_cost_usd'] - actual_total

    battery_soc_pct = 0.0 if battery['capacity_kwh'] == 0 else 100.0 * battery['soc_kwh'] / battery['capacity_kwh']

    return {
        'timestamp': dt.isoformat(),
        'scenario': scenario_name,
        'utility_id': utility_id,
        'season': season_for(dt),
        'tou_period': period,
        'operating_mode': 'island' if island or not grid_available else 'grid_connected',
        'grid_available': grid_available,
        'generation': {
            'solar_kw': round(solar_kw, 4),
            'chp_kw': round(chp_kw, 4),
            'battery_discharge_kw': round(battery_discharge_kw, 4),
            'battery_charge_kw': round(battery_charge_kw, 4),
            'total_onsite_kw': round(solar_kw + chp_kw + battery_discharge_kw, 4),
        },
        'building': {
            'load_kw': round(bldg_load, 4),
            'critical_load_kw': round(building_critical, 4),
            'served_kw': round(building_served, 4),
            'unserved_kw': round(building_unserved, 4),
            'grid_import_kw': round(grid_import_kw, 4),
        },
        'battery': {
            'soc_kwh': round(battery['soc_kwh'], 4),
            'soc_pct': round(battery_soc_pct, 2),
            'capacity_kwh': battery['capacity_kwh'],
            'reserve_kwh': round(battery['reserve_kwh'], 4),
            'charge_kw': round(battery_charge_kw, 4),
            'discharge_kw': round(battery_discharge_kw, 4),
        },
        'neighborhood': {
            'load_kw': round(neighborhood_load, 4),
            'served_by_microgrid_kw': round(neighborhood_served, 4),
            'grid_import_kw': round(neighborhood_grid, 4),
            'unserved_kw': round(neighborhood_unserved, 4),
            'nodes': [
                {
                    'id': n['id'],
                    'name': n['name'],
                    'block': n['block'],
                    'kind': n['kind'],
                    'homes': n['homes'],
                    'priority': n['priority'],
                    'critical': n['critical'],
                    'load_kw': round(n['load_kw'], 4),
                    'microgrid_kw': round(n['microgrid_kw'], 4),
                    'grid_import_kw': round(n.get('grid_import_kw', 0.0), 4),
                    'unserved_kw': round(n['unserved_kw'], 4),
                }
                for n in neighbor_state
            ],
        },
        'flows': {
            'neighbor_export_kw': round(neighbor_export_kw, 4),
            'grid_export_kw': round(grid_export_kw, 4),
            'grid_import_kw': round(grid_import_kw, 4),
            'curtailed_kw': round(curtailed_kw, 4),
            'peak_shave_kw': round(peak_shave_kw, 4),
            'surplus_before_export_kw': round(max(0.0, generation_kw + battery_discharge_kw - bldg_load), 4),
        },
        'economics': {
            **pricing,
            'baseline_cost_usd': baseline['total_cost_usd'],
            'actual_neighborhood_cost_usd': round(actual_neighborhood_cost, 4),
            'actual_total_cost_usd': round(actual_total, 4),
            'community_savings_usd': round(savings, 4),
            'demand_charge_usd_per_kw': demand_charge_rate(dt, utility_id),
        },
        'policy': policy,
    }


def simulate_horizon(start, hours=24, assets=None, neighbors=None, policy=None, scenario='normal_day', overrides=None):
    """Run an hourly Maryland neighborhood simulation and keep battery state."""
    dt = parse_timestamp(start)
    assets = deepcopy(assets or DEFAULT_ASSETS)
    neighbors = deepcopy(neighbors or DEFAULT_NEIGHBORS)
    policy = merge_policy(policy)
    hours = int(hours)
    if hours < 1 or hours > 168:
        raise ValueError('hours must be between 1 and 168')
    preset = SCENARIO_PRESETS.get(scenario) or {}
    if preset.get('month') and dt.month != preset['month']:
        dt = dt.replace(month=preset['month'])

    intervals = []
    peak_import_kw = 0.0
    for step in range(hours):
        ts = dt + timedelta(hours=step)
        step_overrides = deepcopy(overrides) if overrides else {}
        # Horizon runs should follow the clock, not a preset hour lock, unless caller pinned a timestamp per step.
        result = dispatch_interval(
            ts,
            assets=assets,
            neighbors=neighbors,
            policy=policy,
            scenario=scenario,
            overrides={**step_overrides, 'timestamp': ts.isoformat()} if step_overrides or True else None,
        )
        # dispatch_interval may rewrite month/hour from the preset when timestamp override is absent.
        # We always pass timestamp so the horizon stays chronological; recompute solar/load from that clock
        # by supplying explicit solar/load only when the caller asked. The timestamp override prevents
        # preset hour rewriting.
        assets['battery_soc_kwh'] = result['battery']['soc_kwh']
        peak_import_kw = max(peak_import_kw, result['flows']['grid_import_kw'])
        intervals.append(result)

    totals = _summarize_intervals(intervals, policy, peak_import_kw)
    return {
        'start': dt.isoformat(),
        'hours': hours,
        'scenario': scenario,
        'utility': get_utility(policy['utility_id']),
        'policy': policy,
        'intervals': intervals,
        'totals': totals,
    }


def _summarize_intervals(intervals, policy, peak_import_kw):
    def _sum(path):
        total = 0.0
        for item in intervals:
            cursor = item
            for key in path:
                cursor = cursor[key]
            total += float(cursor)
        return total

    building_kwh = _sum(['building', 'load_kw'])
    solar_kwh = _sum(['generation', 'solar_kw'])
    chp_kwh = _sum(['generation', 'chp_kw'])
    neighbor_export = _sum(['flows', 'neighbor_export_kw'])
    grid_export = _sum(['flows', 'grid_export_kw'])
    grid_import = _sum(['flows', 'grid_import_kw'])
    unserved_building = _sum(['building', 'unserved_kw'])
    unserved_neighbors = _sum(['neighborhood', 'unserved_kw'])
    savings = _sum(['economics', 'community_savings_usd'])
    host_cost = _sum(['economics', 'host_net_cost_usd'])
    nm_credit = _sum(['economics', 'net_metering_credit_usd'])
    community_revenue = _sum(['economics', 'community_export_revenue_usd'])
    neighbor_savings = _sum(['economics', 'neighbor_savings_usd'])
    demand_rate = intervals[0]['economics']['demand_charge_usd_per_kw'] if intervals else 0.0
    # Demand charge is a monthly construct; scale the simulated peak as a planning estimate.
    demand_charge = peak_import_kw * demand_rate
    island_hours = sum(1 for item in intervals if item['operating_mode'] == 'island')

    return {
        'building_load_kwh': round(building_kwh, 4),
        'solar_kwh': round(solar_kwh, 4),
        'chp_kwh': round(chp_kwh, 4),
        'neighbor_export_kwh': round(neighbor_export, 4),
        'grid_export_kwh': round(grid_export, 4),
        'grid_import_kwh': round(grid_import, 4),
        'unserved_building_kwh': round(unserved_building, 4),
        'unserved_neighborhood_kwh': round(unserved_neighbors, 4),
        'peak_grid_import_kw': round(peak_import_kw, 4),
        'estimated_demand_charge_usd': round(demand_charge, 4),
        'net_metering_credit_usd': round(nm_credit, 4),
        'community_export_revenue_usd': round(community_revenue, 4),
        'neighbor_savings_usd': round(neighbor_savings, 4),
        'host_net_cost_usd': round(host_cost, 4),
        'community_savings_usd': round(savings, 4),
        'island_hours': island_hours,
        'resilience': {
            'building_served_pct': round(100.0 * (1 - (unserved_building / building_kwh if building_kwh else 0)), 2),
            'neighborhood_served_pct': round(
                100.0 * (
                    1 - (
                        unserved_neighbors / _sum(['neighborhood', 'load_kw'])
                        if _sum(['neighborhood', 'load_kw']) else 0
                    )
                ),
                2,
            ),
        },
        'net_metering_accrual': policy['net_metering_accrual'],
        'utility_id': policy['utility_id'],
    }


def current_status(assets=None, neighbors=None, policy=None, timestamp=None):
    """Live neighborhood power snapshot using the current clock or a provided time."""
    ts = parse_timestamp(timestamp) if timestamp else datetime.now().replace(minute=0, second=0, microsecond=0)
    snapshot = dispatch_interval(ts, assets=assets, neighbors=neighbors, policy=policy, scenario='normal_day')
    snapshot['as_of'] = ts.isoformat()
    return snapshot
