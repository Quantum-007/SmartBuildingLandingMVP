def test_roi_defaults_to_pepco_campus(client):
    response = client.get('/api/v1/platform/roi')
    assert response.status_code == 200
    payload = response.get_json()
    assert payload['success'] is True
    assert payload['inputs']['utility'] == 'pepco'
    assert payload['inputs']['building_sqft'] == 285000
    assert payload['annual_savings_usd'] > 0
    assert payload['payback_years'] > 0
    assert payload['outage_survival_hours'] > 0
    assert payload['peak_reduction_kw'] > 0


def test_roi_accepts_all_maryland_utilities(client):
    for utility in ('pepco', 'bge', 'delmarva', 'potomac_edison', 'smeco'):
        response = client.post('/api/v1/platform/roi', json={
            'utility': utility,
            'building_sqft': 120000,
            'solar_kw': 300,
            'battery_kwh': 600,
            'homes': 24,
        })
        assert response.status_code == 200, utility
        payload = response.get_json()
        assert payload['inputs']['utility'] == utility
        assert payload['annual_savings_usd'] > 0


def test_roi_savings_rise_with_more_solar(client):
    base = client.post('/api/v1/platform/roi', json={
        'utility': 'bge',
        'building_sqft': 90000,
        'solar_kw': 80,
        'battery_kwh': 200,
        'homes': 12,
    }).get_json()
    bigger = client.post('/api/v1/platform/roi', json={
        'utility': 'bge',
        'building_sqft': 90000,
        'solar_kw': 320,
        'battery_kwh': 200,
        'homes': 12,
    }).get_json()
    assert bigger['annual_savings_usd'] > base['annual_savings_usd']
    assert bigger['solar_generation_kwh'] > base['solar_generation_kwh']


def test_roi_rejects_unknown_utility(client):
    response = client.get('/api/v1/platform/roi?utility=unknown-coop')
    assert response.status_code == 400
    assert 'Unknown Maryland utility' in response.get_json()['error']
