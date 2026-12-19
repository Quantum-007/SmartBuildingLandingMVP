import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.main import app
from src.models.database import db
from src.models.user import User, UserRole


class BackendApiTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_health_endpoint(self):
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload['status'], 'ok')

    def test_admin_login(self):
        response = self.client.post('/api/v1/auth/login', json={
            'email': 'admin@quantumestate.com',
            'password': 'admin123',
        })
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn('access_token', payload)
        self.assertEqual(payload['user']['email'], 'admin@quantumestate.com')

    def test_buildings_list(self):
        response = self.client.get('/api/v1/buildings')
        self.assertEqual(response.status_code, 200)
        self.assertIn('buildings', response.get_json())

    def test_default_admin_exists(self):
        with app.app_context():
            admin = User.query.filter_by(email='admin@quantumestate.com').first()
            self.assertIsNotNone(admin)
            self.assertEqual(admin.role, UserRole.OWNER)
            self.assertTrue(admin.check_password('admin123'))


if __name__ == '__main__':
    unittest.main()
