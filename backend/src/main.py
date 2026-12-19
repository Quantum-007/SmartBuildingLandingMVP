import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta

# Import database and models
from src.models.database import db
from src.models.user import User, UserRole
from src.models.building import Building
from src.models.device import Device
from src.models.health import HealthMetric, WearableDevice
from src.models.energy import EnergyConsumption, EnergyProduction
from src.models.maintenance import MaintenanceRequest
from src.models.neighborhood import seed_maryland_neighborhood
import src.models  # noqa: F401  — register remaining tables

# Import route blueprints
from src.routes.auth import auth_bp
from src.routes.user import user_bp
from src.routes.building import building_bp
from src.routes.device import device_bp
from src.routes.health import health_bp
from src.routes.energy import energy_bp
from src.routes.maintenance import maintenance_bp
from src.routes.neighborhood import neighborhood_bp
from src.routes.platform import platform_bp

BASE_DIR = os.path.dirname(__file__)
DATABASE_DIR = os.path.join(BASE_DIR, 'database')
os.makedirs(DATABASE_DIR, exist_ok=True)


def create_app(config_overrides=None):
    app = Flask(__name__, static_folder=os.path.join(BASE_DIR, 'static'))

    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'quantumestate-dev-secret-key-2024')
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'quantumestate-jwt-secret-2024')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)

    if os.environ.get('DATABASE_URL'):
        app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
    else:
        app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(DATABASE_DIR, 'app.db')}"

    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    if config_overrides:
        app.config.update(config_overrides)

    CORS(app, origins="*")
    JWTManager(app)
    db.init_app(app)

    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(user_bp, url_prefix='/api/v1')
    app.register_blueprint(building_bp, url_prefix='/api/v1')
    app.register_blueprint(device_bp, url_prefix='/api/v1')
    app.register_blueprint(health_bp, url_prefix='/api/v1')
    app.register_blueprint(energy_bp, url_prefix='/api/v1')
    app.register_blueprint(maintenance_bp, url_prefix='/api/v1')
    app.register_blueprint(neighborhood_bp, url_prefix='/api/v1')
    app.register_blueprint(platform_bp, url_prefix='/api/v1')

    @app.route('/api/health')
    def api_health():
        return jsonify({'status': 'ok', 'service': 'quantumestate-backend'}), 200

    with app.app_context():
        db.create_all()

        if not User.query.filter_by(email='admin@quantumestate.com').first():
            admin_user = User(
                email='admin@quantumestate.com',
                first_name='Admin',
                last_name='User',
                role=UserRole.OWNER,
                is_active=True,
                email_verified=True
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print("Created default admin user: admin@quantumestate.com / admin123")

        seed_maryland_neighborhood()

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve(path):
        if path.startswith('api/'):
            return jsonify({'error': 'Not found'}), 404

        static_folder_path = app.static_folder
        if static_folder_path is None:
            return "Static folder not configured", 404

        if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
            return send_from_directory(static_folder_path, path)

        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        return jsonify({
            'service': 'QuantumEstate API',
            'health': '/api/health',
            'docs': 'See README.md for available endpoints',
        }), 200

    return app


app = create_app()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
