from src.models.database import db, BaseModel
import enum
from datetime import datetime, timedelta

class DeviceType(enum.Enum):
    CAMERA = 'camera'
    CLEANING_ROBOT = 'cleaning_robot'
    ROBOTIC_ARM = 'robotic_arm'
    AMR = 'amr'
    DRONE = 'drone'
    SOLAR_PANEL = 'solar_panel'
    BATTERY = 'battery'
    GENERATOR = 'generator'
    CHP = 'chp'
    MICROGRID_CONTROLLER = 'microgrid_controller'
    WATER_TANK = 'water_tank'
    SMART_LIGHT = 'smart_light'
    SMART_FAN = 'smart_fan'
    SMART_WINDOW = 'smart_window'
    HVAC = 'hvac'
    SENSOR_TEMPERATURE = 'sensor_temperature'
    SENSOR_HUMIDITY = 'sensor_humidity'
    SENSOR_AIR_QUALITY = 'sensor_air_quality'
    SENSOR_OCCUPANCY = 'sensor_occupancy'
    SENSOR_ENERGY = 'sensor_energy'
    ACCESS_CONTROL = 'access_control'

class DeviceStatus(enum.Enum):
    ONLINE = 'online'
    OFFLINE = 'offline'
    MAINTENANCE = 'maintenance'
    ERROR = 'error'
    UPDATING = 'updating'

class Device(BaseModel):
    __tablename__ = 'devices'
    
    # Basic information
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    device_type = db.Column(db.Enum(DeviceType), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    location = db.Column(db.String(255))  # Floor, room, zone description
    floor_number = db.Column(db.Integer)
    
    # Network information
    mac_address = db.Column(db.String(17), unique=True)
    ip_address = db.Column(db.String(45))  # IPv4 or IPv6
    
    # Device specifications
    firmware_version = db.Column(db.String(50))
    manufacturer = db.Column(db.String(100))
    model = db.Column(db.String(100))
    
    # Maintenance information
    installation_date = db.Column(db.Date)
    last_maintenance = db.Column(db.Date)
    next_maintenance = db.Column(db.Date)
    
    # Status and configuration
    status = db.Column(db.Enum(DeviceStatus), default=DeviceStatus.OFFLINE, nullable=False)
    configuration = db.Column(db.JSON)  # Device-specific settings
    capabilities = db.Column(db.JSON)  # What the device can do
    
    # Relationships
    maintenance_requests = db.relationship('MaintenanceRequest', backref='device', lazy=True)
    energy_consumption = db.relationship('EnergyConsumption', backref='device', lazy=True)
    energy_production = db.relationship('EnergyProduction', backref='device', lazy=True)
    
    def __repr__(self):
        return f'<Device {self.name} ({self.device_type.value})>'
    
    @property
    def is_online(self):
        """Check if device is currently online"""
        return self.status == DeviceStatus.ONLINE
    
    @property
    def needs_maintenance(self):
        """Check if device needs maintenance"""
        if not self.next_maintenance:
            return False
        return datetime.now().date() >= self.next_maintenance
    
    def get_performance_metrics(self):
        """Get device performance metrics"""
        # This would calculate real performance metrics
        # For now, return mock data based on device type
        if self.device_type == DeviceType.CLEANING_ROBOT:
            return {
                'uptime_percentage': 98.5,
                'tasks_completed': 1247,
                'average_task_duration': 45,
                'battery_cycles': 892,
                'distance_traveled_km': 2847.3
            }
        elif self.device_type == DeviceType.SOLAR_PANEL:
            return {
                'efficiency_percentage': 22.5,
                'total_production_kwh': 15420.7,
                'peak_power_kw': 0.5,
                'degradation_rate': 0.5
            }
        elif self.device_type == DeviceType.CHP:
            return {
                'electrical_efficiency_percentage': 38.0,
                'thermal_efficiency_percentage': 42.0,
                'rated_output_kw': 200.0,
                'availability_percentage': 96.4
            }
        elif self.device_type == DeviceType.MICROGRID_CONTROLLER:
            return {
                'uptime_percentage': 99.8,
                'island_events': 3,
                'average_transfer_ms': 18
            }
        elif self.device_type == DeviceType.CAMERA:
            return {
                'uptime_percentage': 99.2,
                'events_detected': 3421,
                'false_positive_rate': 2.1,
                'storage_used_gb': 847.2
            }
        else:
            return {
                'uptime_percentage': 97.8,
                'last_communication': datetime.now().isoformat()
            }
    
    def get_current_status_details(self):
        """Get detailed current status information"""
        base_status = {
            'status': self.status.value,
            'last_seen': datetime.now().isoformat(),  # Mock - would be real last communication
            'firmware_version': self.firmware_version,
            'needs_maintenance': self.needs_maintenance
        }
        
        # Add device-specific status details
        if self.device_type == DeviceType.CLEANING_ROBOT:
            base_status.update({
                'battery_level': 85,
                'current_task': 'scheduled_cleaning',
                'location': self.location
            })
        elif self.device_type == DeviceType.BATTERY:
            base_status.update({
                'charge_percentage': 78.5,
                'voltage': 48.2,
                'temperature': 23.5,
                'is_charging': False
            })
        elif self.device_type == DeviceType.SOLAR_PANEL:
            base_status.update({
                'current_output_kw': 0.42,
                'daily_production_kwh': 8.7,
                'efficiency': 22.1
            })
        elif self.device_type == DeviceType.CHP:
            base_status.update({
                'current_output_kw': 145.0,
                'mode': 'grid_parallel',
                'fuel': 'natural_gas'
            })
        elif self.device_type == DeviceType.MICROGRID_CONTROLLER:
            base_status.update({
                'operating_mode': 'grid_connected',
                'pcc_breaker': 'closed',
                'export_enabled': True
            })
        
        return base_status
    
    def send_command(self, command, parameters=None):
        """Send command to device (mock implementation)"""
        # This would integrate with actual device control systems
        # For now, return success for valid commands
        valid_commands = {
            DeviceType.CLEANING_ROBOT: ['start_cleaning', 'stop_cleaning', 'return_to_dock', 'set_schedule'],
            DeviceType.SMART_LIGHT: ['turn_on', 'turn_off', 'set_brightness', 'set_color'],
            DeviceType.SMART_FAN: ['turn_on', 'turn_off', 'set_speed'],
            DeviceType.SMART_WINDOW: ['open', 'close', 'set_tint'],
            DeviceType.HVAC: ['set_temperature', 'set_mode', 'turn_on', 'turn_off']
        }
        
        device_commands = valid_commands.get(self.device_type, [])
        if command in device_commands:
            return {
                'success': True,
                'message': f'Command {command} sent successfully',
                'command': command,
                'parameters': parameters,
                'timestamp': datetime.now().isoformat()
            }
        else:
            return {
                'success': False,
                'message': f'Command {command} not supported for {self.device_type.value}',
                'supported_commands': device_commands
            }
    
    def to_dict(self, include_details=False):
        """Convert device to dictionary"""
        data = {
            'id': self.id,
            'building_id': self.building_id,
            'device_type': self.device_type.value,
            'name': self.name,
            'location': self.location,
            'floor_number': self.floor_number,
            'status': self.status.value,
            'manufacturer': self.manufacturer,
            'model': self.model,
            'firmware_version': self.firmware_version,
            'installation_date': self.installation_date.isoformat() if self.installation_date else None,
            'last_maintenance': self.last_maintenance.isoformat() if self.last_maintenance else None,
            'next_maintenance': self.next_maintenance.isoformat() if self.next_maintenance else None,
            'needs_maintenance': self.needs_maintenance,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
        
        if include_details:
            data.update({
                'mac_address': self.mac_address,
                'ip_address': self.ip_address,
                'configuration': self.configuration,
                'capabilities': self.capabilities,
                'performance_metrics': self.get_performance_metrics(),
                'current_status': self.get_current_status_details()
            })
        
        return data

