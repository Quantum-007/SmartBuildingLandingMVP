from src.models.database import db, BaseModel
import enum
from datetime import datetime, timedelta
from sqlalchemy import func

class EnergySource(enum.Enum):
    SOLAR = 'solar'
    BATTERY = 'battery'
    GRID = 'grid'
    GENERATOR = 'generator'
    CHP = 'chp'
    MICROGRID = 'microgrid'

class ProductionSource(enum.Enum):
    SOLAR = 'solar'
    WIND = 'wind'
    GENERATOR = 'generator'
    CHP = 'chp'
    OTHER = 'other'

class EnergyConsumption(BaseModel):
    __tablename__ = 'energy_consumption'
    
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'))  # NULL for building-wide metrics
    energy_source = db.Column(db.Enum(EnergySource), nullable=False)
    consumption_kwh = db.Column(db.Numeric(12, 4), nullable=False)
    cost_usd = db.Column(db.Numeric(10, 2))
    recorded_at = db.Column(db.DateTime, nullable=False)
    
    def __repr__(self):
        return f'<EnergyConsumption {self.consumption_kwh} kWh from {self.energy_source.value}>'
    
    @classmethod
    def get_building_consumption(cls, building_id, start_date=None, end_date=None, granularity='hourly'):
        """Get energy consumption data for a building with time aggregation"""
        query = cls.query.filter_by(building_id=building_id)
        
        if start_date:
            query = query.filter(cls.recorded_at >= start_date)
        if end_date:
            query = query.filter(cls.recorded_at <= end_date)
        
        # Group by time period based on granularity
        if granularity == 'hourly':
            time_format = func.date_trunc('hour', cls.recorded_at)
        elif granularity == 'daily':
            time_format = func.date_trunc('day', cls.recorded_at)
        elif granularity == 'monthly':
            time_format = func.date_trunc('month', cls.recorded_at)
        else:
            time_format = cls.recorded_at
        
        results = query.with_entities(
            time_format.label('time_period'),
            cls.energy_source,
            func.sum(cls.consumption_kwh).label('total_consumption'),
            func.sum(cls.cost_usd).label('total_cost')
        ).group_by(time_format, cls.energy_source).all()
        
        # Format results
        consumption_data = {}
        for result in results:
            time_key = result.time_period.isoformat()
            if time_key not in consumption_data:
                consumption_data[time_key] = {}
            
            consumption_data[time_key][result.energy_source.value] = {
                'consumption_kwh': float(result.total_consumption),
                'cost_usd': float(result.total_cost) if result.total_cost else 0
            }
        
        return consumption_data
    
    @classmethod
    def get_current_month_summary(cls, building_id):
        """Get current month energy consumption summary"""
        now = datetime.now()
        start_of_month = datetime(now.year, now.month, 1)
        
        results = cls.query.filter(
            cls.building_id == building_id,
            cls.recorded_at >= start_of_month
        ).with_entities(
            cls.energy_source,
            func.sum(cls.consumption_kwh).label('total_consumption'),
            func.sum(cls.cost_usd).label('total_cost'),
            func.avg(cls.consumption_kwh).label('avg_consumption')
        ).group_by(cls.energy_source).all()
        
        summary = {}
        total_consumption = 0
        total_cost = 0
        
        for result in results:
            source_data = {
                'consumption_kwh': float(result.total_consumption),
                'cost_usd': float(result.total_cost) if result.total_cost else 0,
                'avg_consumption_kwh': float(result.avg_consumption)
            }
            summary[result.energy_source.value] = source_data
            total_consumption += source_data['consumption_kwh']
            total_cost += source_data['cost_usd']
        
        summary['totals'] = {
            'total_consumption_kwh': total_consumption,
            'total_cost_usd': total_cost,
            'month': start_of_month.strftime('%Y-%m')
        }
        
        return summary
    
    def to_dict(self):
        return {
            'id': self.id,
            'building_id': self.building_id,
            'device_id': self.device_id,
            'energy_source': self.energy_source.value,
            'consumption_kwh': float(self.consumption_kwh),
            'cost_usd': float(self.cost_usd) if self.cost_usd else None,
            'recorded_at': self.recorded_at.isoformat(),
            'created_at': self.created_at.isoformat()
        }

class EnergyProduction(BaseModel):
    __tablename__ = 'energy_production'
    
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'))  # Solar panel or generator
    production_source = db.Column(db.Enum(ProductionSource), nullable=False)
    production_kwh = db.Column(db.Numeric(12, 4), nullable=False)
    efficiency_percentage = db.Column(db.Numeric(5, 2))
    weather_conditions = db.Column(db.JSON)  # Temperature, cloud cover, wind
    recorded_at = db.Column(db.DateTime, nullable=False)
    
    def __repr__(self):
        return f'<EnergyProduction {self.production_kwh} kWh from {self.production_source.value}>'
    
    @classmethod
    def get_building_production(cls, building_id, start_date=None, end_date=None, granularity='hourly'):
        """Get energy production data for a building with time aggregation"""
        query = cls.query.filter_by(building_id=building_id)
        
        if start_date:
            query = query.filter(cls.recorded_at >= start_date)
        if end_date:
            query = query.filter(cls.recorded_at <= end_date)
        
        # Group by time period based on granularity
        if granularity == 'hourly':
            time_format = func.date_trunc('hour', cls.recorded_at)
        elif granularity == 'daily':
            time_format = func.date_trunc('day', cls.recorded_at)
        elif granularity == 'monthly':
            time_format = func.date_trunc('month', cls.recorded_at)
        else:
            time_format = cls.recorded_at
        
        results = query.with_entities(
            time_format.label('time_period'),
            cls.production_source,
            func.sum(cls.production_kwh).label('total_production'),
            func.avg(cls.efficiency_percentage).label('avg_efficiency')
        ).group_by(time_format, cls.production_source).all()
        
        # Format results
        production_data = {}
        for result in results:
            time_key = result.time_period.isoformat()
            if time_key not in production_data:
                production_data[time_key] = {}
            
            production_data[time_key][result.production_source.value] = {
                'production_kwh': float(result.total_production),
                'efficiency_percentage': float(result.avg_efficiency) if result.avg_efficiency else None
            }
        
        return production_data
    
    @classmethod
    def get_current_month_summary(cls, building_id):
        """Get current month energy production summary"""
        now = datetime.now()
        start_of_month = datetime(now.year, now.month, 1)
        
        results = cls.query.filter(
            cls.building_id == building_id,
            cls.recorded_at >= start_of_month
        ).with_entities(
            cls.production_source,
            func.sum(cls.production_kwh).label('total_production'),
            func.avg(cls.efficiency_percentage).label('avg_efficiency'),
            func.max(cls.production_kwh).label('peak_production')
        ).group_by(cls.production_source).all()
        
        summary = {}
        total_production = 0
        
        for result in results:
            source_data = {
                'production_kwh': float(result.total_production),
                'avg_efficiency_percentage': float(result.avg_efficiency) if result.avg_efficiency else None,
                'peak_production_kwh': float(result.peak_production)
            }
            summary[result.production_source.value] = source_data
            total_production += source_data['production_kwh']
        
        summary['totals'] = {
            'total_production_kwh': total_production,
            'month': start_of_month.strftime('%Y-%m')
        }
        
        return summary

    @classmethod
    def get_building_generation_mix(cls, building_id, start_date=None, end_date=None):
        """Return solar / CHP / generator production totals for microgrid dispatch."""
        query = cls.query.filter_by(building_id=building_id)
        if start_date:
            query = query.filter(cls.recorded_at >= start_date)
        if end_date:
            query = query.filter(cls.recorded_at <= end_date)

        results = query.with_entities(
            cls.production_source,
            func.sum(cls.production_kwh).label('total_production')
        ).group_by(cls.production_source).all()

        mix = {source.value: 0.0 for source in ProductionSource}
        for result in results:
            mix[result.production_source.value] = float(result.total_production or 0)
        mix['total_production_kwh'] = sum(mix[source.value] for source in ProductionSource)
        mix['dispatchable_kwh'] = mix[ProductionSource.CHP.value] + mix[ProductionSource.GENERATOR.value]
        mix['variable_kwh'] = mix[ProductionSource.SOLAR.value] + mix[ProductionSource.WIND.value]
        return mix
    
    def to_dict(self):
        return {
            'id': self.id,
            'building_id': self.building_id,
            'device_id': self.device_id,
            'production_source': self.production_source.value,
            'production_kwh': float(self.production_kwh),
            'efficiency_percentage': float(self.efficiency_percentage) if self.efficiency_percentage else None,
            'weather_conditions': self.weather_conditions,
            'recorded_at': self.recorded_at.isoformat(),
            'created_at': self.created_at.isoformat()
        }

class BatteryStatus(BaseModel):
    __tablename__ = 'battery_status'
    
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False)
    charge_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    voltage = db.Column(db.Numeric(8, 2))
    current_amps = db.Column(db.Numeric(8, 2))
    temperature_celsius = db.Column(db.Numeric(5, 2))
    charge_cycles = db.Column(db.Integer)
    health_percentage = db.Column(db.Numeric(5, 2))
    is_charging = db.Column(db.Boolean, default=False, nullable=False)
    estimated_runtime_hours = db.Column(db.Numeric(6, 2))
    recorded_at = db.Column(db.DateTime, nullable=False)
    
    device = db.relationship('Device', backref='battery_status_history')
    
    def __repr__(self):
        return f'<BatteryStatus {self.charge_percentage}% - Device {self.device_id}>'
    
    @classmethod
    def get_latest_status(cls, device_id):
        """Get the latest battery status for a device"""
        return cls.query.filter_by(device_id=device_id).order_by(cls.recorded_at.desc()).first()
    
    @classmethod
    def get_building_battery_summary(cls, building_id):
        """Get battery status summary for all batteries in a building"""
        # Get all battery devices in the building
        from src.models.device import Device, DeviceType
        
        battery_devices = Device.query.filter_by(
            building_id=building_id,
            device_type=DeviceType.BATTERY
        ).all()
        
        summary = {
            'total_batteries': len(battery_devices),
            'batteries': [],
            'overall_stats': {
                'avg_charge_percentage': 0,
                'total_capacity_kwh': 0,
                'available_capacity_kwh': 0,
                'batteries_charging': 0,
                'batteries_healthy': 0
            }
        }
        
        total_charge = 0
        for device in battery_devices:
            latest_status = cls.get_latest_status(device.id)
            if latest_status:
                battery_info = {
                    'device_id': device.id,
                    'device_name': device.name,
                    'charge_percentage': float(latest_status.charge_percentage),
                    'health_percentage': float(latest_status.health_percentage) if latest_status.health_percentage else None,
                    'is_charging': latest_status.is_charging,
                    'temperature_celsius': float(latest_status.temperature_celsius) if latest_status.temperature_celsius else None,
                    'estimated_runtime_hours': float(latest_status.estimated_runtime_hours) if latest_status.estimated_runtime_hours else None,
                    'last_updated': latest_status.recorded_at.isoformat()
                }
                summary['batteries'].append(battery_info)
                
                # Update overall stats
                total_charge += battery_info['charge_percentage']
                if latest_status.is_charging:
                    summary['overall_stats']['batteries_charging'] += 1
                if latest_status.health_percentage and latest_status.health_percentage > 80:
                    summary['overall_stats']['batteries_healthy'] += 1
        
        if summary['total_batteries'] > 0:
            summary['overall_stats']['avg_charge_percentage'] = total_charge / summary['total_batteries']
        
        return summary
    
    def get_health_status(self):
        """Get battery health status based on various metrics"""
        health_score = 100
        issues = []
        
        # Check charge percentage
        if self.charge_percentage < 20:
            health_score -= 20
            issues.append('Low charge level')
        
        # Check health percentage
        if self.health_percentage and self.health_percentage < 80:
            health_score -= 30
            issues.append('Battery degradation detected')
        
        # Check temperature
        if self.temperature_celsius:
            if self.temperature_celsius > 40:
                health_score -= 25
                issues.append('High temperature')
            elif self.temperature_celsius < 0:
                health_score -= 15
                issues.append('Low temperature')
        
        # Check charge cycles
        if self.charge_cycles and self.charge_cycles > 1000:
            health_score -= 10
            issues.append('High cycle count')
        
        status = 'excellent'
        if health_score < 60:
            status = 'poor'
        elif health_score < 80:
            status = 'fair'
        elif health_score < 95:
            status = 'good'
        
        return {
            'health_score': max(0, health_score),
            'status': status,
            'issues': issues
        }
    
    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'charge_percentage': float(self.charge_percentage),
            'voltage': float(self.voltage) if self.voltage else None,
            'current_amps': float(self.current_amps) if self.current_amps else None,
            'temperature_celsius': float(self.temperature_celsius) if self.temperature_celsius else None,
            'charge_cycles': self.charge_cycles,
            'health_percentage': float(self.health_percentage) if self.health_percentage else None,
            'is_charging': self.is_charging,
            'estimated_runtime_hours': float(self.estimated_runtime_hours) if self.estimated_runtime_hours else None,
            'health_status': self.get_health_status(),
            'recorded_at': self.recorded_at.isoformat(),
            'created_at': self.created_at.isoformat()
        }

