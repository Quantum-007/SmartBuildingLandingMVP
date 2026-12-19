import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, send_from_directory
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
from src.models.neighborhood import Neighborhood, NeighborhoodNode, NeighborhoodSimulation, seed_maryland_neighborhood

# Import route blueprints
from src.routes.auth import auth_bp
from src.routes.user import user_bp
from src.routes.building import building_bp
from src.routes.device import device_bp
from src.routes.health import health_bp
from src.routes.energy import energy_bp
from src.routes.maintenance import maintenance_bp
from src.routes.neighborhood import neighborhood_bp


def create_app(config_overrides=None):
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))

    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'quantumestate-dev-secret-key-2024')
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'quantumestate-jwt-secret-2024')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)

    # Database configuration - use SQLite for development, PostgreSQL for production
    if os.environ.get('DATABASE_URL'):
        app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
    else:
        db_dir = os.path.join(os.path.dirname(__file__), 'database')
        os.makedirs(db_dir, exist_ok=True)
        app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(db_dir, 'app.db')}"

    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    if config_overrides:
        app.config.update(config_overrides)

    # Initialize extensions
    CORS(app, origins="*")  # Allow all origins for development
    jwt = JWTManager(app)
    db.init_app(app)

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(user_bp, url_prefix='/api/v1')
    app.register_blueprint(building_bp, url_prefix='/api/v1')
    app.register_blueprint(device_bp, url_prefix='/api/v1')
    app.register_blueprint(health_bp, url_prefix='/api/v1')
    app.register_blueprint(energy_bp, url_prefix='/api/v1')
    app.register_blueprint(maintenance_bp, url_prefix='/api/v1')
    app.register_blueprint(neighborhood_bp, url_prefix='/api/v1')

    # Create database tables
    with app.app_context():
        db.create_all()

        # Create default admin user if not exists
        if not User.query.filter_by(email='admin@quantumestate.com').first():
            admin_user = User(
                email='admin@quantumestate.com',
                first_name='Admin',
                last_name='User',
                role=UserRole.OWNER,
                is_active=True,
                email_verified=True
            )
            admin_user.set_password('admin123')  # Change in production
            db.session.add(admin_user)
            db.session.commit()
            print("Created default admin user: admin@quantumestate.com / admin123")

        seed_maryland_neighborhood()

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve(path):
        static_folder_path = app.static_folder
        if static_folder_path is None:
                return "Static folder not configured", 404

        if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
            return send_from_directory(static_folder_path, path)
        else:
            index_path = os.path.join(static_folder_path, 'index.html')
            if os.path.exists(index_path):
                return send_from_directory(static_folder_path, 'index.html')
            else:
                return "index.html not found", 404

    return app


app = create_app()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
