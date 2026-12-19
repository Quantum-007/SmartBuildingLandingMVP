import os
import sys

import pytest

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
REPO_ROOT = os.path.abspath(os.path.join(BACKEND_ROOT, '..'))
sys.path.insert(0, BACKEND_ROOT)
for package in ('feeder_twin', 'mpc_optimizer', 'telemetry_stream', 'protocol_gateway'):
    src = os.path.join(REPO_ROOT, 'packages', package, 'src')
    if os.path.isdir(src):
        sys.path.insert(0, src)

from src.main import create_app
from src.models.database import db


@pytest.fixture
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'JWT_SECRET_KEY': 'test-secret',
        'SECRET_KEY': 'test-secret',
    })
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_header(client):
    response = client.post('/api/v1/auth/login', json={
        'email': 'admin@quantumestate.com',
        'password': 'admin123',
    })
    assert response.status_code == 200, response.get_json()
    token = response.get_json()['access_token']
    return {'Authorization': f'Bearer {token}'}
