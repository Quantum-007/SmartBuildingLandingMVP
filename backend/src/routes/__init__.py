from src.routes.auth import auth_bp
from src.routes.user import user_bp
from src.routes.building import building_bp
from src.routes.device import device_bp
from src.routes.health import health_bp
from src.routes.energy import energy_bp
from src.routes.maintenance import maintenance_bp
from src.routes.neighborhood import neighborhood_bp
from src.routes.platform import platform_bp

__all__ = [
    'auth_bp',
    'user_bp',
    'building_bp',
    'device_bp',
    'health_bp',
    'energy_bp',
    'maintenance_bp',
    'neighborhood_bp',
    'platform_bp',
]
