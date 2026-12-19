from src.models.database import db, BaseModel
import enum
from datetime import datetime, timedelta

class MaintenancePriority(enum.Enum):
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'

class MaintenanceCategory(enum.Enum):
    ELECTRICAL = 'electrical'
    PLUMBING = 'plumbing'
    HVAC = 'hvac'
    SECURITY = 'security'
    CLEANING = 'cleaning'
    ROBOTICS = 'robotics'
    ENERGY_SYSTEMS = 'energy_systems'
    IT_SYSTEMS = 'it_systems'
    STRUCTURAL = 'structural'
    OTHER = 'other'

class MaintenanceStatus(enum.Enum):
    OPEN = 'open'
    ASSIGNED = 'assigned'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    ON_HOLD = 'on_hold'

class RobotTaskType(enum.Enum):
    CLEANING = 'cleaning'
    FOOD_SERVICE = 'food_service'
    DELIVERY = 'delivery'
    INSPECTION = 'inspection'
    SECURITY_PATROL = 'security_patrol'

class TaskStatus(enum.Enum):
    STARTED = 'started'
    COMPLETED = 'completed'
    FAILED = 'failed'
    CANCELLED = 'cancelled'
    PAUSED = 'paused'

class MaintenanceRequest(BaseModel):
    __tablename__ = 'maintenance_requests'
    
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'))  # NULL for general building maintenance
    requested_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Request details
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.Enum(MaintenancePriority), nullable=False, default=MaintenancePriority.MEDIUM)
    category = db.Column(db.Enum(MaintenanceCategory), nullable=False)
    status = db.Column(db.Enum(MaintenanceStatus), nullable=False, default=MaintenanceStatus.OPEN)
    location = db.Column(db.String(255))
    
    # Cost and time estimates
    estimated_cost = db.Column(db.Numeric(10, 2))
    actual_cost = db.Column(db.Numeric(10, 2))
    estimated_duration_hours = db.Column(db.Integer)
    actual_duration_hours = db.Column(db.Integer)
    
    # Scheduling
    scheduled_date = db.Column(db.DateTime)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    
    # Additional information
    notes = db.Column(db.Text)
    attachments = db.Column(db.JSON)  # File URLs, photos, documents
    
    def __repr__(self):
        return f'<MaintenanceRequest {self.title} - {self.status.value}>'
    
    @property
    def is_overdue(self):
        """Check if maintenance request is overdue"""
        if self.scheduled_date and self.status not in [MaintenanceStatus.COMPLETED, MaintenanceStatus.CANCELLED]:
            return datetime.now() > self.scheduled_date
        return False
    
    @property
    def duration_hours(self):
        """Calculate actual duration if completed"""
        if self.started_at and self.completed_at:
            duration = self.completed_at - self.started_at
            return duration.total_seconds() / 3600
        return None
    
    def assign_to_user(self, user_id):
        """Assign maintenance request to a user"""
        self.assigned_to = user_id
        self.status = MaintenanceStatus.ASSIGNED
        self.save()
    
    def start_work(self):
        """Mark maintenance request as in progress"""
        self.status = MaintenanceStatus.IN_PROGRESS
        self.started_at = datetime.now()
        self.save()
    
    def complete_work(self, actual_cost=None, notes=None):
        """Mark maintenance request as completed"""
        self.status = MaintenanceStatus.COMPLETED
        self.completed_at = datetime.now()
        if actual_cost:
            self.actual_cost = actual_cost
        if notes:
            self.notes = notes
        
        # Calculate actual duration
        if self.started_at:
            self.actual_duration_hours = int(self.duration_hours or 0)
        
        self.save()
    
    @classmethod
    def get_building_summary(cls, building_id):
        """Get maintenance summary for a building"""
        requests = cls.query.filter_by(building_id=building_id).all()
        
        summary = {
            'total_requests': len(requests),
            'by_status': {},
            'by_priority': {},
            'by_category': {},
            'overdue_count': 0,
            'avg_completion_time_hours': 0,
            'total_cost': 0
        }
        
        completed_requests = []
        total_cost = 0
        
        for request in requests:
            # Count by status
            status = request.status.value
            summary['by_status'][status] = summary['by_status'].get(status, 0) + 1
            
            # Count by priority
            priority = request.priority.value
            summary['by_priority'][priority] = summary['by_priority'].get(priority, 0) + 1
            
            # Count by category
            category = request.category.value
            summary['by_category'][category] = summary['by_category'].get(category, 0) + 1
            
            # Check if overdue
            if request.is_overdue:
                summary['overdue_count'] += 1
            
            # Track completed requests for averages
            if request.status == MaintenanceStatus.COMPLETED:
                if request.duration_hours:
                    completed_requests.append(request.duration_hours)
                if request.actual_cost:
                    total_cost += float(request.actual_cost)
        
        # Calculate averages
        if completed_requests:
            summary['avg_completion_time_hours'] = sum(completed_requests) / len(completed_requests)
        summary['total_cost'] = total_cost
        
        return summary
    
    def to_dict(self, include_details=False):
        """Convert maintenance request to dictionary"""
        data = {
            'id': self.id,
            'building_id': self.building_id,
            'device_id': self.device_id,
            'title': self.title,
            'description': self.description,
            'priority': self.priority.value,
            'category': self.category.value,
            'status': self.status.value,
            'location': self.location,
            'is_overdue': self.is_overdue,
            'scheduled_date': self.scheduled_date.isoformat() if self.scheduled_date else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
        
        if include_details:
            data.update({
                'requested_by': self.requested_by,
                'assigned_to': self.assigned_to,
                'estimated_cost': float(self.estimated_cost) if self.estimated_cost else None,
                'actual_cost': float(self.actual_cost) if self.actual_cost else None,
                'estimated_duration_hours': self.estimated_duration_hours,
                'actual_duration_hours': self.actual_duration_hours,
                'started_at': self.started_at.isoformat() if self.started_at else None,
                'completed_at': self.completed_at.isoformat() if self.completed_at else None,
                'duration_hours': self.duration_hours,
                'notes': self.notes,
                'attachments': self.attachments
            })
        
        return data

class RobotSchedule(BaseModel):
    __tablename__ = 'robot_schedules'
    
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False)
    task_type = db.Column(db.Enum(RobotTaskType), nullable=False)
    schedule_name = db.Column(db.String(255), nullable=False)
    cron_expression = db.Column(db.String(100))  # For recurring tasks
    target_location = db.Column(db.String(255))
    task_parameters = db.Column(db.JSON)  # Task-specific configuration
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_executed = db.Column(db.DateTime)
    next_execution = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    device = db.relationship('Device', backref='robot_schedules')
    creator = db.relationship('User', foreign_keys=[created_by])
    task_logs = db.relationship('RobotTaskLog', backref='robot_schedule', lazy=True)
    
    def __repr__(self):
        return f'<RobotSchedule {self.schedule_name} - {self.task_type.value}>'
    
    def execute_task(self):
        """Execute the scheduled robot task"""
        # This would integrate with actual robot control systems
        # For now, create a task log entry
        task_log = RobotTaskLog(
            robot_schedule_id=self.id,
            device_id=self.device_id,
            task_type=self.task_type,
            status=TaskStatus.STARTED,
            started_at=datetime.now()
        )
        task_log.save()
        
        self.last_executed = datetime.now()
        self.save()
        
        return task_log
    
    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'task_type': self.task_type.value,
            'schedule_name': self.schedule_name,
            'cron_expression': self.cron_expression,
            'target_location': self.target_location,
            'task_parameters': self.task_parameters,
            'is_active': self.is_active,
            'last_executed': self.last_executed.isoformat() if self.last_executed else None,
            'next_execution': self.next_execution.isoformat() if self.next_execution else None,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class RobotTaskLog(BaseModel):
    __tablename__ = 'robot_task_logs'
    
    robot_schedule_id = db.Column(db.Integer, db.ForeignKey('robot_schedules.id'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False)
    task_type = db.Column(db.Enum(RobotTaskType), nullable=False)
    status = db.Column(db.Enum(TaskStatus), nullable=False)
    started_at = db.Column(db.DateTime, nullable=False)
    completed_at = db.Column(db.DateTime)
    duration_seconds = db.Column(db.Integer)
    distance_traveled_meters = db.Column(db.Numeric(8, 2))
    battery_used_percentage = db.Column(db.Numeric(5, 2))
    errors_encountered = db.Column(db.JSON)
    performance_metrics = db.Column(db.JSON)
    
    device = db.relationship('Device', backref='task_logs')
    
    def __repr__(self):
        return f'<RobotTaskLog {self.task_type.value} - {self.status.value}>'
    
    @property
    def duration(self):
        """Calculate task duration"""
        if self.started_at and self.completed_at:
            duration = self.completed_at - self.started_at
            return duration.total_seconds()
        return None
    
    def complete_task(self, success=True, distance_traveled=None, battery_used=None, errors=None, metrics=None):
        """Mark task as completed"""
        self.completed_at = datetime.now()
        self.status = TaskStatus.COMPLETED if success else TaskStatus.FAILED
        self.duration_seconds = int(self.duration or 0)
        
        if distance_traveled:
            self.distance_traveled_meters = distance_traveled
        if battery_used:
            self.battery_used_percentage = battery_used
        if errors:
            self.errors_encountered = errors
        if metrics:
            self.performance_metrics = metrics
        
        self.save()
    
    @classmethod
    def get_robot_performance(cls, device_id, days=30):
        """Get robot performance summary for the last N days"""
        start_date = datetime.now() - timedelta(days=days)
        
        logs = cls.query.filter(
            cls.device_id == device_id,
            cls.started_at >= start_date
        ).all()
        
        if not logs:
            return None
        
        completed_tasks = [log for log in logs if log.status == TaskStatus.COMPLETED]
        failed_tasks = [log for log in logs if log.status == TaskStatus.FAILED]
        
        total_distance = sum(float(log.distance_traveled_meters or 0) for log in completed_tasks)
        total_duration = sum(log.duration_seconds or 0 for log in completed_tasks)
        total_battery_used = sum(float(log.battery_used_percentage or 0) for log in completed_tasks)
        
        performance = {
            'period_days': days,
            'total_tasks': len(logs),
            'completed_tasks': len(completed_tasks),
            'failed_tasks': len(failed_tasks),
            'success_rate': (len(completed_tasks) / len(logs)) * 100 if logs else 0,
            'total_distance_meters': total_distance,
            'total_duration_hours': total_duration / 3600,
            'avg_task_duration_minutes': (total_duration / len(completed_tasks) / 60) if completed_tasks else 0,
            'total_battery_used_percentage': total_battery_used,
            'avg_battery_per_task': (total_battery_used / len(completed_tasks)) if completed_tasks else 0
        }
        
        return performance
    
    def to_dict(self):
        return {
            'id': self.id,
            'robot_schedule_id': self.robot_schedule_id,
            'device_id': self.device_id,
            'task_type': self.task_type.value,
            'status': self.status.value,
            'started_at': self.started_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'duration_seconds': self.duration_seconds,
            'distance_traveled_meters': float(self.distance_traveled_meters) if self.distance_traveled_meters else None,
            'battery_used_percentage': float(self.battery_used_percentage) if self.battery_used_percentage else None,
            'errors_encountered': self.errors_encountered,
            'performance_metrics': self.performance_metrics,
            'created_at': self.created_at.isoformat()
        }

