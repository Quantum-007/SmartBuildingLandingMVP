from datetime import datetime


def test_login_and_neighborhood_profile(client, auth_header):
    response = client.get('/api/v1/neighborhood', headers=auth_header)
    assert response.status_code == 200
    payload = response.get_json()['neighborhood']
    assert payload['state'] == 'MD'
    assert payload['city'] == 'Bethesda'
    assert payload['utility_id'] == 'pepco'
    assert len(payload['nodes']) == 6
    assert payload['assets']['solar_capacity_kw'] == 450


def test_neighborhood_status_reports_generation_and_flows(client, auth_header):
    response = client.get(
        '/api/v1/neighborhood/status?timestamp=2026-07-15T13:00:00',
        headers=auth_header,
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data['utility_id'] == 'pepco'
    assert data['generation']['solar_kw'] > 0
    assert 'neighbor_export_kw' in data['flows']
    assert data['neighborhood']['state'] == 'MD'
    assert data['economics']['community_savings_usd'] is not None


def test_status_requires_auth(client):
    response = client.get('/api/v1/neighborhood/status')
    assert response.status_code == 401


def test_rates_endpoint_includes_net_metering_rules(client, auth_header):
    response = client.get('/api/v1/neighborhood/rates?utility_id=pepco', headers=auth_header)
    assert response.status_code == 200
    data = response.get_json()
    assert data['utility']['id'] == 'pepco'
    assert data['net_metering']['regulation'] == 'COMAR 20.50.10'
    assert data['utility']['indefinite_accrual_available'] is True


def test_update_export_policy(client, auth_header):
    response = client.put('/api/v1/neighborhood/policy', headers=auth_header, json={
        'export_to_neighbors': False,
        'max_neighbor_export_kw': 50,
        'community_share_rate_usd_per_kwh': 0.11,
        'peak_shave_threshold_kw': 160,
    })
    assert response.status_code == 200
    policy = response.get_json()['policy']
    assert policy['export_to_neighbors'] is False
    assert policy['max_neighbor_export_kw'] == 50
    assert policy['community_share_rate_usd_per_kwh'] == 0.11

    status = client.post('/api/v1/neighborhood/dispatch', headers=auth_header, json={
        'timestamp': '2026-07-15T13:00:00',
        'overrides': {
            'timestamp': '2026-07-15T13:00:00',
            'solar_kw': 400,
            'building_load_kw': 150,
            'chp_kw': 0,
            'battery_soc_kwh': 800,
        },
        'persist_battery': False,
    })
    assert status.status_code == 200
    assert status.get_json()['flows']['neighbor_export_kw'] == 0


def test_invalid_policy_returns_400(client, auth_header):
    response = client.put('/api/v1/neighborhood/policy', headers=auth_header, json={
        'max_export_kw': 9000,
    })
    assert response.status_code == 400


def test_simulate_summer_peak_and_fetch_result(client, auth_header):
    response = client.post('/api/v1/neighborhood/simulate', headers=auth_header, json={
        'scenario': 'summer_peak',
        'hours': 8,
        'start': '2026-07-15T12:00:00',
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data['scenario'] == 'summer_peak'
    assert data['hours'] == 8
    assert len(data['intervals']) == 8
    simulation_id = data['simulation_id']

    listed = client.get('/api/v1/neighborhood/simulations', headers=auth_header)
    assert listed.status_code == 200
    assert any(item['id'] == simulation_id for item in listed.get_json()['simulations'])

    detail = client.get(f'/api/v1/neighborhood/simulations/{simulation_id}', headers=auth_header)
    assert detail.status_code == 200
    assert len(detail.get_json()['simulation']['intervals']) == 8


def test_simulate_unknown_scenario(client, auth_header):
    response = client.post('/api/v1/neighborhood/simulate', headers=auth_header, json={
        'scenario': 'mars_colony',
    })
    assert response.status_code == 400
    assert 'supported_scenarios' in response.get_json()


def test_outage_mode_islands_microgrid(client, auth_header):
    response = client.post('/api/v1/neighborhood/outage', headers=auth_header, json={
        'outage': True,
        'timestamp': '2026-07-15T13:00:00',
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data['operating_mode'] == 'outage'
    assert data['status']['operating_mode'] == 'island'
    assert data['status']['flows']['grid_import_kw'] == 0

    restored = client.post('/api/v1/neighborhood/outage', headers=auth_header, json={
        'outage': False,
        'timestamp': '2026-07-15T13:00:00',
    })
    assert restored.status_code == 200
    assert restored.get_json()['operating_mode'] == 'grid_connected'


def test_savings_endpoint(client, auth_header):
    response = client.get(
        '/api/v1/neighborhood/savings?hours=12&scenario=normal_day&start=2026-07-15T00:00:00',
        headers=auth_header,
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data['utility_id'] == 'pepco'
    assert data['hours'] == 12
    assert 'community_savings_usd' in data
    assert 'net_metering_credit_usd' in data
    assert data['resilience']['building_served_pct'] >= 0


def test_scenarios_list(client, auth_header):
    response = client.get('/api/v1/neighborhood/scenarios', headers=auth_header)
    assert response.status_code == 200
    ids = {item['id'] for item in response.get_json()['scenarios']}
    assert {'normal_day', 'summer_peak', 'utility_outage', 'island_mode'} <= ids


def test_energy_summary_includes_microgrid(client, auth_header):
    neighborhood = client.get('/api/v1/neighborhood', headers=auth_header).get_json()['neighborhood']
    building_id = neighborhood['host_building_id']
    response = client.get(f'/api/v1/energy/buildings/{building_id}/summary', headers=auth_header)
    assert response.status_code == 200
    data = response.get_json()
    assert data['microgrid_status']['utility_id'] == 'pepco'
    assert data['microgrid_status']['island_capable'] is True


def test_record_chp_production(client, auth_header):
    neighborhood = client.get('/api/v1/neighborhood', headers=auth_header).get_json()['neighborhood']
    building_id = neighborhood['host_building_id']
    created = client.post('/api/v1/energy/production', headers=auth_header, json={
        'building_id': building_id,
        'production_source': 'chp',
        'production_kwh': 180.5,
        'recorded_at': datetime(2026, 7, 15, 16).isoformat(),
        'efficiency_percentage': 38.0,
    })
    assert created.status_code == 201
    production = client.get(f'/api/v1/energy/buildings/{building_id}/production', headers=auth_header)
    assert production.status_code == 200
    mix = production.get_json()['generation_mix']
    assert mix['chp'] == 180.5
    assert mix['dispatchable_kwh'] == 180.5
