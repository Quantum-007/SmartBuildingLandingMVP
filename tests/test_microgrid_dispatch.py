from datetime import datetime

import pytest

from src.services.microgrid import (
    DEFAULT_ASSETS,
    DEFAULT_NEIGHBORS,
    building_load_kw,
    dispatch_interval,
    merge_policy,
    simulate_horizon,
    solar_output_kw,
)


NOON = datetime(2026, 7, 15, 13)
NIGHT = datetime(2026, 7, 15, 2)
PEAK = datetime(2026, 7, 15, 16)


def test_solar_is_zero_at_night_and_positive_at_noon():
    assert solar_output_kw(NIGHT, 450) == 0
    assert solar_output_kw(NOON, 450) > 300


def test_building_load_is_higher_on_summer_afternoon():
    afternoon = building_load_kw(PEAK, 210)
    overnight = building_load_kw(NIGHT, 210)
    assert afternoon > overnight


def test_surplus_solar_charges_battery_and_exports_to_neighbors():
    result = dispatch_interval(
        NOON,
        scenario='normal_day',
        overrides={
            'timestamp': NOON.isoformat(),
            'solar_kw': 420,
            'building_load_kw': 180,
            'chp_kw': 0,
            'battery_soc_kwh': 640,  # already at the 80% charge target
            'neighbor_loads': {node['id']: 10 for node in DEFAULT_NEIGHBORS},
        },
    )
    assert result['generation']['solar_kw'] == 420
    assert result['building']['served_kw'] == 180
    assert result['building']['unserved_kw'] == 0
    assert result['flows']['neighbor_export_kw'] == 60  # six nodes at 10 kW
    assert result['operating_mode'] == 'grid_connected'
    assert result['flows']['grid_export_kw'] > 0


def test_export_policy_can_disable_neighbor_sharing():
    policy = merge_policy({'export_to_neighbors': False, 'export_to_grid': True})
    result = dispatch_interval(
        NOON,
        policy=policy,
        overrides={
            'timestamp': NOON.isoformat(),
            'solar_kw': 400,
            'building_load_kw': 150,
            'chp_kw': 0,
            'battery_soc_kwh': 800,  # full battery so surplus cannot charge
            'neighbor_loads': {node['id']: 12 for node in DEFAULT_NEIGHBORS},
        },
    )
    assert result['flows']['neighbor_export_kw'] == 0
    assert result['flows']['grid_export_kw'] > 0


def test_peak_shaving_discharges_battery_on_pepco_summer_peak():
    policy = merge_policy({'peak_shave_enabled': True, 'peak_shave_threshold_kw': 50})
    result = dispatch_interval(
        PEAK,
        policy=policy,
        scenario='summer_peak',
        overrides={
            'timestamp': PEAK.isoformat(),
            'solar_kw': 40,
            'building_load_kw': 260,
            'chp_kw': 80,
            'battery_soc_kwh': 600,
        },
    )
    assert result['tou_period'] == 'on_peak'
    assert result['generation']['battery_discharge_kw'] > 0
    assert result['building']['unserved_kw'] == 0


def test_island_mode_serves_critical_neighbors_before_homes():
    result = dispatch_interval(
        NOON,
        scenario='utility_outage',
        overrides={
            'timestamp': NOON.isoformat(),
            'solar_kw': 120,
            'building_load_kw': 90,
            'chp_kw': 40,
            'battery_soc_kwh': 280,  # at island reserve, so battery cannot backfill homes
            'grid_available': False,
            'neighbor_loads': {
                'clinic': 28,
                'community_center': 18,
                'elm_street': 40,
                'maple_court': 40,
                'cedar_block': 40,
                'school_annex': 40,
            },
        },
    )
    assert result['operating_mode'] == 'island'
    assert result['grid_available'] is False
    assert result['flows']['grid_import_kw'] == 0
    nodes = {node['id']: node for node in result['neighborhood']['nodes']}
    assert nodes['clinic']['microgrid_kw'] == 28
    assert nodes['community_center']['microgrid_kw'] == 18
    # Limited surplus after host + critical loads; at least one home block is short.
    home_unserved = sum(nodes[key]['unserved_kw'] for key in ('elm_street', 'maple_court', 'cedar_block', 'school_annex'))
    assert home_unserved > 0
    assert result['building']['unserved_kw'] == 0


def test_island_mode_does_not_import_from_utility():
    result = dispatch_interval(
        NIGHT,
        scenario='island_mode',
        overrides={
            'timestamp': NIGHT.isoformat(),
            'solar_kw': 0,
            'building_load_kw': 120,
            'chp_kw': 200,
            'battery_soc_kwh': 560,
            'grid_available': False,
        },
    )
    assert result['operating_mode'] == 'island'
    assert result['flows']['grid_import_kw'] == 0
    assert result['flows']['grid_export_kw'] == 0
    assert result['generation']['chp_kw'] == 200


def test_indefinite_accrual_increases_export_credit_vs_annual_payout():
    overrides = {
        'timestamp': NOON.isoformat(),
        'solar_kw': 430,
        'building_load_kw': 140,
        'chp_kw': 0,
        'battery_soc_kwh': 800,
        'neighbor_loads': {node['id']: 0 for node in DEFAULT_NEIGHBORS},
    }
    annual = dispatch_interval(NOON, policy=merge_policy({'net_metering_accrual': 'annual_payout', 'export_to_neighbors': False}), overrides=overrides)
    indefinite = dispatch_interval(NOON, policy=merge_policy({'net_metering_accrual': 'indefinite_accrual', 'export_to_neighbors': False}), overrides=overrides)
    assert annual['flows']['grid_export_kw'] > 0
    assert indefinite['economics']['net_metering_credit_usd'] > annual['economics']['net_metering_credit_usd']


def test_simulate_horizon_tracks_battery_and_savings():
    result = simulate_horizon(datetime(2026, 7, 15, 0), hours=24, scenario='normal_day')
    assert result['hours'] == 24
    assert len(result['intervals']) == 24
    totals = result['totals']
    assert totals['solar_kwh'] > 0
    assert totals['building_load_kwh'] > 0
    assert 'community_savings_usd' in totals
    assert totals['resilience']['building_served_pct'] == 100
    # Battery state is carried forward rather than reset each hour.
    soc_values = [interval['battery']['soc_kwh'] for interval in result['intervals']]
    assert len(set(round(value, 3) for value in soc_values)) > 1


def test_outage_horizon_reports_island_hours_and_unserved_risk():
    result = simulate_horizon(datetime(2026, 7, 15, 0), hours=6, scenario='utility_outage')
    assert result['totals']['island_hours'] == 6
    assert all(interval['operating_mode'] == 'island' for interval in result['intervals'])
    assert all(interval['flows']['grid_import_kw'] == 0 for interval in result['intervals'])


def test_invalid_policy_and_horizon_are_rejected():
    with pytest.raises(ValueError):
        merge_policy({'battery_reserve_pct': 120})
    with pytest.raises(ValueError):
        merge_policy({'max_export_kw': 5000})
    with pytest.raises(ValueError):
        simulate_horizon(NOON, hours=0)
    with pytest.raises(ValueError):
        dispatch_interval(NOON, scenario='not_a_scenario')


def test_default_assets_include_solar_battery_and_chp():
    assert DEFAULT_ASSETS['solar_capacity_kw'] > 0
    assert DEFAULT_ASSETS['battery_capacity_kwh'] > 0
    assert DEFAULT_ASSETS['chp_capacity_kw'] > 0
    assert any(node['critical'] for node in DEFAULT_NEIGHBORS)
