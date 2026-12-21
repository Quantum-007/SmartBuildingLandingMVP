"""Maryland neighborhood ROI and microgrid sizing planner.

Uses the same modeled Pepco / BGE / Delmarva / Potomac Edison / SMECO tariffs as
the neighborhood dispatch engine. Figures are planning estimates for the product
calculator, not a customer bill or interconnection study.
"""

from __future__ import annotations

from src.services.maryland_rates import DEFAULT_COMMUNITY_SHARE_USD_PER_KWH, get_utility

SOLAR_YIELD_KWH_PER_KW = 1320.0
BUILDING_KWH_PER_SQFT = 16.5
BUILDING_W_PER_SQFT = 4.2
HOME_ANNUAL_KWH = 11800.0
HOME_CRITICAL_KW = 1.2
SOLAR_CAPEX_USD_PER_KW = 2200.0
BATTERY_CAPEX_USD_PER_KWH = 650.0
CONTROLS_BASE_USD = 45000.0
HOME_INTERCONNECT_USD = 800.0
USABLE_DOD = 0.85
BATTERY_C_RATE = 0.5
SELF_CONSUMPTION_FRACTION = 0.78
BUILDING_SOLAR_COVER = 0.72
NEIGHBOR_COVER_FRACTION = 0.35
PEAK_SHAVE_FRACTION = 0.18
MPC_DISPATCH_UPLIFT = 0.12
CAMPUS_SQFT = 285000.0
CAMPUS_CRITICAL_KW = 95.0
MIN_CRITICAL_KW = 25.0
OUTAGE_SOLAR_HOURS = 3.8
MAX_SOLAR_SUPPORT_HOURS = 8.0

DEFAULT_INPUTS = {
    'utility': 'pepco',
    'building_sqft': 285000.0,
    'solar_kw': 450.0,
    'battery_kwh': 800.0,
    'homes': 36,
}

INPUT_LIMITS = {
    'building_sqft': (5000.0, 750000.0),
    'solar_kw': (0.0, 2000.0),
    'battery_kwh': (0.0, 8000.0),
    'homes': (0, 80),
}


def _clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def _as_float(value, default):
    if value is None or value == '':
        return float(default)
    return float(value)


def _as_int(value, default):
    if value is None or value == '':
        return int(default)
    return int(float(value))


def normalize_roi_inputs(payload=None):
    payload = payload or {}
    utility_id = payload.get('utility') or payload.get('utility_id') or DEFAULT_INPUTS['utility']
    utility = get_utility(utility_id)
    building_sqft = _clamp(
        _as_float(payload.get('building_sqft', payload.get('buildingSqFt')), DEFAULT_INPUTS['building_sqft']),
        *INPUT_LIMITS['building_sqft'],
    )
    solar_kw = _clamp(
        _as_float(payload.get('solar_kw', payload.get('solarKw')), DEFAULT_INPUTS['solar_kw']),
        *INPUT_LIMITS['solar_kw'],
    )
    battery_kwh = _clamp(
        _as_float(payload.get('battery_kwh', payload.get('batteryKwh')), DEFAULT_INPUTS['battery_kwh']),
        *INPUT_LIMITS['battery_kwh'],
    )
    homes = int(_clamp(
        _as_int(payload.get('homes', payload.get('homesPowered')), DEFAULT_INPUTS['homes']),
        *INPUT_LIMITS['homes'],
    ))
    return {
        'utility': utility['id'],
        'utility_name': utility['name'],
        'building_sqft': building_sqft,
        'solar_kw': solar_kw,
        'battery_kwh': battery_kwh,
        'homes': homes,
        'commercial_rate': (
            utility['commercial_usd_per_kwh']['summer'] + utility['commercial_usd_per_kwh']['winter']
        ) / 2.0,
        'residential_rate': (
            utility['residential_flat_usd_per_kwh']['summer'] + utility['residential_flat_usd_per_kwh']['winter']
        ) / 2.0,
        'commodity_rate': (
            utility['commodity_usd_per_kwh']['summer'] + utility['commodity_usd_per_kwh']['winter']
        ) / 2.0,
        'demand_rate': (
            utility['commercial_demand_usd_per_kw']['summer'] + utility['commercial_demand_usd_per_kw']['winter']
        ) / 2.0,
        'territory': utility['territory'],
    }


def compute_roi(payload=None):
    inputs = normalize_roi_inputs(payload)
    annual_load_kwh = inputs['building_sqft'] * BUILDING_KWH_PER_SQFT
    peak_kw = inputs['building_sqft'] * BUILDING_W_PER_SQFT / 1000.0
    solar_kwh = inputs['solar_kw'] * SOLAR_YIELD_KWH_PER_KW
    self_consumed_kwh = min(solar_kwh * SELF_CONSUMPTION_FRACTION, annual_load_kwh * BUILDING_SOLAR_COVER)
    surplus_kwh = max(0.0, solar_kwh - self_consumed_kwh)
    neighborhood_kwh = min(surplus_kwh, inputs['homes'] * HOME_ANNUAL_KWH * NEIGHBOR_COVER_FRACTION)
    remaining_export_kwh = max(0.0, surplus_kwh - neighborhood_kwh)

    energy_savings = (
        self_consumed_kwh * inputs['commercial_rate']
        + neighborhood_kwh * max(0.0, inputs['residential_rate'] - DEFAULT_COMMUNITY_SHARE_USD_PER_KWH)
        + remaining_export_kwh * inputs['commodity_rate']
    )

    battery_kw = inputs['battery_kwh'] * BATTERY_C_RATE
    peak_reduction_kw = min(peak_kw * PEAK_SHAVE_FRACTION, battery_kw, inputs['solar_kw'] * 0.4)
    peak_reduction_kw = max(0.0, peak_reduction_kw)
    demand_savings = peak_reduction_kw * inputs['demand_rate'] * 12.0
    remaining_grid_kwh = max(0.0, annual_load_kwh - self_consumed_kwh)
    mpc_uplift = remaining_grid_kwh * inputs['commercial_rate'] * MPC_DISPATCH_UPLIFT
    annual_savings = energy_savings + demand_savings + mpc_uplift

    capex = (
        inputs['solar_kw'] * SOLAR_CAPEX_USD_PER_KW
        + inputs['battery_kwh'] * BATTERY_CAPEX_USD_PER_KWH
        + CONTROLS_BASE_USD
        + inputs['homes'] * HOME_INTERCONNECT_USD
    )
    payback_years = capex / annual_savings if annual_savings > 0 else None

    critical_kw = max(MIN_CRITICAL_KW, CAMPUS_CRITICAL_KW * (inputs['building_sqft'] / CAMPUS_SQFT))
    island_load_kw = critical_kw + inputs['homes'] * HOME_CRITICAL_KW
    usable_kwh = inputs['battery_kwh'] * USABLE_DOD
    solar_support_kwh = min(inputs['solar_kw'] * OUTAGE_SOLAR_HOURS, island_load_kw * MAX_SOLAR_SUPPORT_HOURS)
    outage_hours = (usable_kwh + solar_support_kwh) / island_load_kw if island_load_kw > 0 else 0.0
    peak_reduction_pct = (peak_reduction_kw / peak_kw * 100.0) if peak_kw > 0 else 0.0

    return {
        'success': True,
        'source': 'live',
        'inputs': {
            'utility': inputs['utility'],
            'utility_name': inputs['utility_name'],
            'territory': inputs['territory'],
            'building_sqft': round(inputs['building_sqft'], 1),
            'solar_kw': round(inputs['solar_kw'], 2),
            'battery_kwh': round(inputs['battery_kwh'], 2),
            'homes': inputs['homes'],
        },
        'rates': {
            'commercial_usd_per_kwh': round(inputs['commercial_rate'], 4),
            'residential_usd_per_kwh': round(inputs['residential_rate'], 4),
            'commodity_usd_per_kwh': round(inputs['commodity_rate'], 4),
            'demand_usd_per_kw_month': round(inputs['demand_rate'], 2),
            'community_share_usd_per_kwh': DEFAULT_COMMUNITY_SHARE_USD_PER_KWH,
        },
        'annual_load_kwh': round(annual_load_kwh, 1),
        'solar_generation_kwh': round(solar_kwh, 1),
        'self_consumed_kwh': round(self_consumed_kwh, 1),
        'neighborhood_export_kwh': round(neighborhood_kwh, 1),
        'annual_savings_usd': round(annual_savings, 2),
        'energy_savings_usd': round(energy_savings, 2),
        'demand_savings_usd': round(demand_savings, 2),
        'mpc_uplift_usd': round(mpc_uplift, 2),
        'capex_usd': round(capex, 2),
        'payback_years': None if payback_years is None else round(payback_years, 2),
        'peak_kw': round(peak_kw, 2),
        'peak_reduction_kw': round(peak_reduction_kw, 2),
        'peak_reduction_pct': round(peak_reduction_pct, 2),
        'outage_survival_hours': round(outage_hours, 2),
        'notes': [
            'Maryland solar yield modeled at 1,320 kWh per kW-year.',
            'Tariffs are representative Pepco, BGE, Delmarva, Potomac Edison, and SMECO planning rates.',
            'MPC dispatch uplift is a 12% planning factor on remaining grid energy, separate from the 89.05% design-day benchmark.',
        ],
    }
