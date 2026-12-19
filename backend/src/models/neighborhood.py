from src.models.database import db, BaseModel
from datetime import datetime
import enum


class NeighborhoodNodeKind(enum.Enum):
    RESIDENTIAL_BLOCK = 'residential_block'
    CRITICAL_FACILITY = 'critical_facility'
    COMMUNITY = 'community'
    SCHOOL = 'school'


class OperatingMode(enum.Enum):
    GRID_CONNECTED = 'grid_connected'
    ISLAND = 'island'
    OUTAGE = 'outage'


class Neighborhood(BaseModel):
    __tablename__ = 'neighborhoods'

    name = db.Column(db.String(255), nullable=False)
    host_building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    city = db.Column(db.String(100), nullable=False, default='Bethesda')
    county = db.Column(db.String(100), nullable=False, default='Montgomery')
    state = db.Column(db.String(50), nullable=False, default='MD')
    utility_id = db.Column(db.String(50), nullable=False, default='pepco')
    timezone = db.Column(db.String(50), nullable=False, default='America/New_York')
    assets = db.Column(db.JSON, nullable=False)
    policy = db.Column(db.JSON, nullable=False)
    operating_mode = db.Column(db.Enum(OperatingMode), nullable=False, default=OperatingMode.GRID_CONNECTED)

    host_building = db.relationship('Building', backref='neighborhoods')
    nodes = db.relationship('NeighborhoodNode', backref='neighborhood', lazy=True, cascade='all, delete-orphan')
    simulations = db.relationship('NeighborhoodSimulation', backref='neighborhood', lazy=True, cascade='all, delete-orphan')

    def to_dict(self, include_nodes=True):
        data = {
            'id': self.id,
            'name': self.name,
            'host_building_id': self.host_building_id,
            'city': self.city,
            'county': self.county,
            'state': self.state,
            'utility_id': self.utility_id,
            'timezone': self.timezone,
            'assets': self.assets,
            'policy': self.policy,
            'operating_mode': self.operating_mode.value if self.operating_mode else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_nodes:
            data['nodes'] = [node.to_dict() for node in self.nodes]
        return data


class NeighborhoodNode(BaseModel):
    __tablename__ = 'neighborhood_nodes'

    neighborhood_id = db.Column(db.Integer, db.ForeignKey('neighborhoods.id'), nullable=False)
    node_key = db.Column(db.String(80), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    block = db.Column(db.String(120), nullable=False)
    kind = db.Column(db.Enum(NeighborhoodNodeKind), nullable=False)
    homes = db.Column(db.Integer, default=0, nullable=False)
    priority = db.Column(db.Integer, nullable=False, default=10)
    critical = db.Column(db.Boolean, default=False, nullable=False)
    base_load_kw = db.Column(db.Numeric(10, 3), nullable=False)

    def to_dispatch_dict(self):
        return {
            'id': self.node_key,
            'name': self.name,
            'block': self.block,
            'kind': self.kind.value,
            'homes': self.homes,
            'priority': self.priority,
            'critical': self.critical,
            'base_load_kw': float(self.base_load_kw),
        }

    def to_dict(self):
        data = self.to_dispatch_dict()
        data.update({
            'db_id': self.id,
            'neighborhood_id': self.neighborhood_id,
        })
        return data


class NeighborhoodSimulation(BaseModel):
    __tablename__ = 'neighborhood_simulations'

    neighborhood_id = db.Column(db.Integer, db.ForeignKey('neighborhoods.id'), nullable=False)
    scenario = db.Column(db.String(80), nullable=False)
    hours = db.Column(db.Integer, nullable=False, default=24)
    started_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    request_payload = db.Column(db.JSON)
    result_totals = db.Column(db.JSON)
    result_intervals = db.Column(db.JSON)

    def to_dict(self, include_intervals=False):
        data = {
            'id': self.id,
            'neighborhood_id': self.neighborhood_id,
            'scenario': self.scenario,
            'hours': self.hours,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'request_payload': self.request_payload,
            'totals': self.result_totals,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_intervals:
            data['intervals'] = self.result_intervals
        return data


def seed_maryland_neighborhood():
    """Create the default Bethesda host building and surrounding neighborhood."""
    from src.models.building import Building
    from src.models.device import Device, DeviceType, DeviceStatus
    from src.services.microgrid import DEFAULT_ASSETS, DEFAULT_NEIGHBORS, DEFAULT_POLICY

    neighborhood = Neighborhood.query.filter_by(name='Bethesda Community Microgrid').first()
    if neighborhood:
        return neighborhood

    building = Building.query.filter_by(name='QuantumEstate Bethesda').first()
    if not building:
        building = Building(
            name='QuantumEstate Bethesda',
            address='4800 Montgomery Lane',
            city='Bethesda',
            state='MD',
            zip_code='20814',
            country='USA',
            total_floors=12,
            total_area_sqft=285000,
            max_occupancy=1400,
            timezone='America/New_York',
            building_config={
                'microgrid': {
                    'utility_id': 'pepco',
                    'solar_capacity_kw': DEFAULT_ASSETS['solar_capacity_kw'],
                    'chp_capacity_kw': DEFAULT_ASSETS['chp_capacity_kw'],
                    'battery_capacity_kwh': DEFAULT_ASSETS['battery_capacity_kwh'],
                    'export_to_neighbors': True,
                    'operating_mode': 'grid_connected',
                }
            },
        )
        db.session.add(building)
        db.session.flush()

        devices = [
            Device(
                building_id=building.id,
                device_type=DeviceType.SOLAR_PANEL,
                name='Rooftop PV Array',
                location='Roof',
                status=DeviceStatus.ONLINE,
                manufacturer='QuantumEnergy',
                model='QE-PV-450',
            ),
            Device(
                building_id=building.id,
                device_type=DeviceType.BATTERY,
                name='Campus Battery',
                location='Level B1',
                status=DeviceStatus.ONLINE,
                manufacturer='QuantumEnergy',
                model='QE-BESS-800',
            ),
            Device(
                building_id=building.id,
                device_type=DeviceType.CHP,
                name='Campus CHP Plant',
                location='Central Plant',
                status=DeviceStatus.ONLINE,
                manufacturer='QuantumEnergy',
                model='QE-CHP-200',
            ),
            Device(
                building_id=building.id,
                device_type=DeviceType.MICROGRID_CONTROLLER,
                name='Neighborhood Microgrid Controller',
                location='Central Plant',
                status=DeviceStatus.ONLINE,
                manufacturer='QuantumEnergy',
                model='QE-MGC-1',
            ),
        ]
        db.session.add_all(devices)

    neighborhood = Neighborhood(
        name='Bethesda Community Microgrid',
        host_building_id=building.id,
        city='Bethesda',
        county='Montgomery',
        state='MD',
        utility_id='pepco',
        assets=dict(DEFAULT_ASSETS),
        policy=dict(DEFAULT_POLICY),
        operating_mode=OperatingMode.GRID_CONNECTED,
    )
    db.session.add(neighborhood)
    db.session.flush()

    kind_map = {
        'residential_block': NeighborhoodNodeKind.RESIDENTIAL_BLOCK,
        'critical_facility': NeighborhoodNodeKind.CRITICAL_FACILITY,
        'community': NeighborhoodNodeKind.COMMUNITY,
        'school': NeighborhoodNodeKind.SCHOOL,
    }
    for neighbor in DEFAULT_NEIGHBORS:
        db.session.add(NeighborhoodNode(
            neighborhood_id=neighborhood.id,
            node_key=neighbor['id'],
            name=neighbor['name'],
            block=neighbor['block'],
            kind=kind_map[neighbor['kind']],
            homes=neighbor['homes'],
            priority=neighbor['priority'],
            critical=neighbor['critical'],
            base_load_kw=neighbor['base_load_kw'],
        ))

    db.session.commit()
    return neighborhood
