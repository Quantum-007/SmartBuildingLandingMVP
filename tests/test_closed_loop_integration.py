"""Cross-package closed-loop integration for the Maryland neighborhood platform."""

from __future__ import annotations

import os
import sys

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BACKEND_ROOT = os.path.join(REPO_ROOT, 'backend')
sys.path.insert(0, BACKEND_ROOT)

from src.main import create_app
from src.models.database import db
from src.services.platform_runtime import get_runtime, reset_runtime


@pytest.fixture
def app():
    reset_runtime()
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'JWT_SECRET_KEY': 'test-secret',
        'SECRET_KEY': 'integration-secret',
    })
    yield application
    reset_runtime()
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_feeder_solve_returns_forty_nodes_inside_ansi_band(client):
    response = client.get('/api/v1/feeder/solve')
    assert response.status_code == 200, response.get_json()
    payload = response.get_json()
    assert payload['v_base_kv'] == 12.47
    assert payload['customer_nodes'] == 40
    assert len(payload['nodes']) == 40
    assert payload['converged'] is True
    assert payload['ansi_c84_1']['min_pu'] == 0.95
    assert payload['ansi_c84_1']['max_pu'] == 1.05
    assert 'hot_spot_c' in payload['transformer']


def test_mpc_optimize_and_benchmark_use_highs(client):
    optimize = client.post('/api/v1/mpc/optimize', json={
        'scenario': 'summer_heatwave',
        'utility': 'pepco',
        'hours': 4,
    })
    assert optimize.status_code == 200, optimize.get_json()
    body = optimize.get_json()
    assert body['success'] is True
    assert body['solver'] == 'highs'
    assert body['n_steps'] == 16

    benchmark = client.get('/api/v1/mpc/benchmark?utility=pepco&scenario=summer_heatwave&hours=24')
    assert benchmark.status_code == 200, benchmark.get_json()
    report = benchmark.get_json()['report']
    assert report['utility'] == 'pepco'
    assert 'cost_savings_pct' in report
    assert 'peak_reduction_pct' in report
    assert report['mpc_island_survival_h'] >= report['naive_island_survival_h']


def test_gateway_hil_status_dispatch_and_openadr(client):
    status = client.get('/api/v1/gateway/status')
    assert status.status_code == 200, status.get_json()
    payload = status.get_json()
    assert payload['hil_started'] is True
    assert payload['protocols']['bacnet_ip'] is True
    assert payload['protocols']['modbus_tcp'] is True
    assert payload['protocols']['openadr_2_0b'] is True
    assert payload['protocols']['ieee_2030_5'] is True
    assert payload['watchdog']['state'] in {'healthy', 'degraded', 'recovery', 'failover'}

    dispatch = client.post('/api/v1/gateway/dispatch', json={
        'point_id': 'lighting.lighting_pct',
        'value': 140.0,
    })
    assert dispatch.status_code == 200, dispatch.get_json()
    result = dispatch.get_json()['results'][0]
    assert result['clamped'] is True
    assert result['applied'] <= 100.0

    event = client.post('/api/v1/gateway/openadr-event', json={
        'event_id': 'PEPCO-DR-1001',
        'shed_kw': 40.0,
        'active': True,
    })
    assert event.status_code == 200, event.get_json()
    body = event.get_json()
    assert body['event']['event_id'] == 'PEPCO-DR-1001'
    assert body['event']['shed_kw'] == 40.0


def test_closed_loop_step_signs_payload_and_validates_limits(client):
    response = client.post('/api/v1/platform/step', json={'publish': True, 'hours': 4})
    assert response.status_code == 200, response.get_json()
    payload = response.get_json()
    assert payload['signed'] is True
    assert payload['signature']
    assert payload['tick'] >= 1
    assert payload['mpc']['success'] is True
    assert payload['feeder']['customer_nodes'] == 40
    assert 'voltage_ok' in payload['feeder']
    assert 'thermal_ok' in payload['feeder']
    assert payload['hil_telemetry']
    assert payload['timestamp']
    runtime = get_runtime()
    assert runtime.bus.latest_seq >= 1


def test_feeder_island_and_resilience(client):
    island = client.post('/api/v1/feeder/island', json={'hour': 14, 'available_kw': 1750})
    assert island.status_code == 200, island.get_json()
    body = island.get_json()
    assert 'feasible' in body
    assert 'frequency_hz' in body

    resilience = client.get('/api/v1/feeder/resilience?trials=2&hours=6&seed=42')
    assert resilience.status_code == 200, resilience.get_json()
    report = resilience.get_json()
    assert 'saidi_improvement_pct' in report
    assert 'twin' in report
    assert 'saidi_minutes' in report['twin']
    assert 'saifi' in report['twin']
