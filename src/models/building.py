from src.models.database import db, BaseModel
import enum

class Building(BaseModel):
    __tablename__ = 'buildings'
    
    # Basic information
    name = db.Column(db.String(255), nullable=False)
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    zip_code = db.Column(db.String(20), nullable=False)
    country = db.Column(db.String(50), nullable=False, default='USA')
    
    # Building specifications
    total_floors = db.Column(db.Integer, nullable=False)
    total_area_sqft = db.Column(db.Integer, nullable=False)
    max_occupancy = db.Column(db.Integer, nullable=False)
    timezone = db.Column(db.String(50), nullable=False, default='America/New_York')
    
    # Configuration
    building_config = db.Column(db.JSON)  # Building-specific settings
    
    # Relationships
    devices = db.relationship('Device', backref='building', lazy=True, cascade='all, delete-orphan')
    maintenance_requests = db.relationship('MaintenanceRequest', backref='building', lazy=True, cascade='all, delete-orphan')
    energy_consumption = db.relationship('EnergyConsumption', backref='building', lazy=True, cascade='all, delete-orphan')
    energy_production = db.relationship('EnergyProduction', backref='building', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Building {self.name}>'
    
    @property
    def full_address(self):
        """Get formatted full address"""
        return f"{self.address}, {self.city}, {self.state} {self.zip_code}"
    
    def get_current_occupancy(self):
        """Calculate current building occupancy"""
        # This would integrate with occupancy sensors
        # For now, return a mock value
        return 87  # Mock current occupancy
    
    def get_energy_status(self):
        """Get current energy status summary"""
        # This would aggregate real-time energy data
        return {
            'consumption_kwh': 245.7,
            'production_kwh': 189.3,
            'battery_charge': 78.5,
            'grid_status': 'connected'
        }

    def get_microgrid_status(self):
        """Get host-building microgrid status for Maryland neighborhood sharing."""
        config = self.building_config or {}
        microgrid = config.get('microgrid', {})
        energy = self.get_energy_status()
        production = energy.get('production_kwh', 0)
        consumption = energy.get('consumption_kwh', 0)
        surplus = max(0.0, production - consumption)
        return {
            'building_id': self.id,
            'state': self.state,
            'city': self.city,
            'utility_id': microgrid.get('utility_id', 'pepco' if self.state == 'MD' else None),
            'operating_mode': microgrid.get('operating_mode', energy.get('grid_status', 'connected')),
            'solar_kw': microgrid.get('solar_capacity_kw'),
            'chp_kw': microgrid.get('chp_capacity_kw'),
            'battery_kwh': microgrid.get('battery_capacity_kwh'),
            'surplus_kwh': surplus,
            'neighborhood_export_enabled': microgrid.get('export_to_neighbors', self.state == 'MD'),
            'island_capable': True
        }
    
    def get_system_status(self):
        """Get building systems status summary"""
        online_devices = len([d for d in self.devices if d.status == 'online'])
        offline_devices = len([d for d in self.devices if d.status == 'offline'])
        maintenance_alerts = len([r for r in self.maintenance_requests if r.status == 'open' and r.priority in ['high', 'critical']])
        
        return {
            'total_devices': len(self.devices),
            'online_devices': online_devices,
            'offline_devices': offline_devices,
            'maintenance_alerts': maintenance_alerts
        }
    
    def to_dict(self, include_details=False):
        """Convert building to dictionary"""
        data = {
            'id': self.id,
            'name': self.name,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'zip_code': self.zip_code,
            'country': self.country,
            'full_address': self.full_address,
            'total_floors': self.total_floors,
            'total_area_sqft': self.total_area_sqft,
            'max_occupancy': self.max_occupancy,
            'current_occupancy': self.get_current_occupancy(),
            'timezone': self.timezone,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
        
        if include_details:
            data.update({
                'energy_status': self.get_energy_status(),
                'microgrid_status': self.get_microgrid_status(),
                'system_status': self.get_system_status(),
                'building_config': self.building_config
            })
        
        return data

