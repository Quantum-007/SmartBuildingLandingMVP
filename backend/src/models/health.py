from src.models.database import db, BaseModel
import enum
from datetime import datetime, timedelta

class HealthMetricType(enum.Enum):
    HEART_RATE = 'heart_rate'
    STEPS = 'steps'
    CALORIES_BURNED = 'calories_burned'
    DISTANCE_WALKED = 'distance_walked'
    SLEEP_DURATION = 'sleep_duration'
    SLEEP_QUALITY = 'sleep_quality'
    STRESS_LEVEL = 'stress_level'
    SPO2 = 'spo2'
    BLOOD_PRESSURE_SYSTOLIC = 'blood_pressure_systolic'
    BLOOD_PRESSURE_DIASTOLIC = 'blood_pressure_diastolic'
    BODY_TEMPERATURE = 'body_temperature'
    WEIGHT = 'weight'
    BODY_FAT_PERCENTAGE = 'body_fat_percentage'

class MealType(enum.Enum):
    BREAKFAST = 'breakfast'
    LUNCH = 'lunch'
    DINNER = 'dinner'
    SNACK = 'snack'

class WearableDevice(BaseModel):
    __tablename__ = 'wearable_devices'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    device_brand = db.Column(db.String(50), nullable=False)  # 'apple_watch', 'fitbit', 'garmin'
    device_model = db.Column(db.String(100))
    device_serial = db.Column(db.String(255), unique=True)
    pairing_date = db.Column(db.DateTime, default=datetime.utcnow)
    last_sync = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    sync_settings = db.Column(db.JSON)  # What data to sync, frequency, etc.
    
    # Relationships
    health_metrics = db.relationship('HealthMetric', backref='wearable_device', lazy=True)
    
    def __repr__(self):
        return f'<WearableDevice {self.device_brand} - {self.user.email}>'
    
    def sync_data(self):
        """Simulate syncing data from wearable device"""
        # This would integrate with actual wearable APIs
        self.last_sync = datetime.utcnow()
        self.save()
        return True
    
    def to_dict(self):
        return {
            'id': self.id,
            'device_brand': self.device_brand,
            'device_model': self.device_model,
            'device_serial': self.device_serial,
            'pairing_date': self.pairing_date.isoformat(),
            'last_sync': self.last_sync.isoformat() if self.last_sync else None,
            'is_active': self.is_active,
            'sync_settings': self.sync_settings,
            'created_at': self.created_at.isoformat()
        }

class HealthMetric(BaseModel):
    __tablename__ = 'health_metrics'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    wearable_device_id = db.Column(db.Integer, db.ForeignKey('wearable_devices.id'))
    metric_type = db.Column(db.Enum(HealthMetricType), nullable=False)
    value = db.Column(db.Numeric(10, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    recorded_at = db.Column(db.DateTime, nullable=False)
    
    def __repr__(self):
        return f'<HealthMetric {self.metric_type.value}: {self.value} {self.unit}>'
    
    @classmethod
    def get_user_metrics(cls, user_id, metric_type=None, start_date=None, end_date=None):
        """Get health metrics for a user with optional filtering"""
        query = cls.query.filter_by(user_id=user_id)
        
        if metric_type:
            query = query.filter_by(metric_type=metric_type)
        
        if start_date:
            query = query.filter(cls.recorded_at >= start_date)
        
        if end_date:
            query = query.filter(cls.recorded_at <= end_date)
        
        return query.order_by(cls.recorded_at.desc()).all()
    
    @classmethod
    def get_daily_summary(cls, user_id, date=None):
        """Get daily health summary for a user"""
        if not date:
            date = datetime.now().date()
        
        start_datetime = datetime.combine(date, datetime.min.time())
        end_datetime = datetime.combine(date, datetime.max.time())
        
        metrics = cls.query.filter(
            cls.user_id == user_id,
            cls.recorded_at >= start_datetime,
            cls.recorded_at <= end_datetime
        ).all()
        
        summary = {}
        for metric in metrics:
            metric_type = metric.metric_type.value
            if metric_type not in summary:
                summary[metric_type] = {
                    'values': [],
                    'unit': metric.unit,
                    'latest': None,
                    'average': None,
                    'min': None,
                    'max': None
                }
            
            summary[metric_type]['values'].append(float(metric.value))
            if not summary[metric_type]['latest'] or metric.recorded_at > summary[metric_type]['latest']:
                summary[metric_type]['latest'] = metric.recorded_at.isoformat()
        
        # Calculate statistics
        for metric_type, data in summary.items():
            values = data['values']
            if values:
                data['average'] = sum(values) / len(values)
                data['min'] = min(values)
                data['max'] = max(values)
                data['count'] = len(values)
        
        return summary
    
    def to_dict(self):
        return {
            'id': self.id,
            'metric_type': self.metric_type.value,
            'value': float(self.value),
            'unit': self.unit,
            'recorded_at': self.recorded_at.isoformat(),
            'wearable_device_id': self.wearable_device_id,
            'created_at': self.created_at.isoformat()
        }

class NutritionLog(BaseModel):
    __tablename__ = 'nutrition_logs'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    meal_type = db.Column(db.Enum(MealType), nullable=False)
    food_item = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    calories = db.Column(db.Numeric(8, 2))
    protein_grams = db.Column(db.Numeric(6, 2))
    carbs_grams = db.Column(db.Numeric(6, 2))
    fat_grams = db.Column(db.Numeric(6, 2))
    fiber_grams = db.Column(db.Numeric(6, 2))
    sugar_grams = db.Column(db.Numeric(6, 2))
    sodium_mg = db.Column(db.Numeric(8, 2))
    logged_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='nutrition_logs')
    
    def __repr__(self):
        return f'<NutritionLog {self.food_item} - {self.user.email}>'
    
    @classmethod
    def get_daily_nutrition(cls, user_id, date=None):
        """Get daily nutrition summary for a user"""
        if not date:
            date = datetime.now().date()
        
        start_datetime = datetime.combine(date, datetime.min.time())
        end_datetime = datetime.combine(date, datetime.max.time())
        
        logs = cls.query.filter(
            cls.user_id == user_id,
            cls.logged_at >= start_datetime,
            cls.logged_at <= end_datetime
        ).all()
        
        totals = {
            'calories': 0,
            'protein_grams': 0,
            'carbs_grams': 0,
            'fat_grams': 0,
            'fiber_grams': 0,
            'sugar_grams': 0,
            'sodium_mg': 0
        }
        
        meals = {meal_type.value: [] for meal_type in MealType}
        
        for log in logs:
            # Add to totals
            for key in totals:
                value = getattr(log, key)
                if value:
                    totals[key] += float(value)
            
            # Group by meal type
            meals[log.meal_type.value].append(log.to_dict())
        
        return {
            'date': date.isoformat(),
            'totals': totals,
            'meals': meals,
            'total_items': len(logs)
        }
    
    def to_dict(self):
        return {
            'id': self.id,
            'meal_type': self.meal_type.value,
            'food_item': self.food_item,
            'quantity': float(self.quantity),
            'unit': self.unit,
            'calories': float(self.calories) if self.calories else None,
            'protein_grams': float(self.protein_grams) if self.protein_grams else None,
            'carbs_grams': float(self.carbs_grams) if self.carbs_grams else None,
            'fat_grams': float(self.fat_grams) if self.fat_grams else None,
            'fiber_grams': float(self.fiber_grams) if self.fiber_grams else None,
            'sugar_grams': float(self.sugar_grams) if self.sugar_grams else None,
            'sodium_mg': float(self.sodium_mg) if self.sodium_mg else None,
            'logged_at': self.logged_at.isoformat(),
            'created_at': self.created_at.isoformat()
        }

class WorkoutSession(BaseModel):
    __tablename__ = 'workout_sessions'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    workout_type = db.Column(db.String(100), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    calories_burned = db.Column(db.Numeric(8, 2))
    average_heart_rate = db.Column(db.Integer)
    max_heart_rate = db.Column(db.Integer)
    distance_miles = db.Column(db.Numeric(6, 2))
    notes = db.Column(db.Text)
    started_at = db.Column(db.DateTime, nullable=False)
    ended_at = db.Column(db.DateTime, nullable=False)
    
    user = db.relationship('User', backref='workout_sessions')
    
    def __repr__(self):
        return f'<WorkoutSession {self.workout_type} - {self.user.email}>'
    
    @classmethod
    def get_weekly_summary(cls, user_id, start_date=None):
        """Get weekly workout summary for a user"""
        if not start_date:
            # Get current week (Monday to Sunday)
            today = datetime.now().date()
            start_date = today - timedelta(days=today.weekday())
        
        end_date = start_date + timedelta(days=6)
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        workouts = cls.query.filter(
            cls.user_id == user_id,
            cls.started_at >= start_datetime,
            cls.started_at <= end_datetime
        ).all()
        
        summary = {
            'week_start': start_date.isoformat(),
            'week_end': end_date.isoformat(),
            'total_workouts': len(workouts),
            'total_duration_minutes': sum(w.duration_minutes for w in workouts),
            'total_calories_burned': sum(float(w.calories_burned) for w in workouts if w.calories_burned),
            'total_distance_miles': sum(float(w.distance_miles) for w in workouts if w.distance_miles),
            'workout_types': {},
            'workouts': [w.to_dict() for w in workouts]
        }
        
        # Group by workout type
        for workout in workouts:
            workout_type = workout.workout_type
            if workout_type not in summary['workout_types']:
                summary['workout_types'][workout_type] = {
                    'count': 0,
                    'total_duration': 0,
                    'total_calories': 0
                }
            
            summary['workout_types'][workout_type]['count'] += 1
            summary['workout_types'][workout_type]['total_duration'] += workout.duration_minutes
            if workout.calories_burned:
                summary['workout_types'][workout_type]['total_calories'] += float(workout.calories_burned)
        
        return summary
    
    def to_dict(self):
        return {
            'id': self.id,
            'workout_type': self.workout_type,
            'duration_minutes': self.duration_minutes,
            'calories_burned': float(self.calories_burned) if self.calories_burned else None,
            'average_heart_rate': self.average_heart_rate,
            'max_heart_rate': self.max_heart_rate,
            'distance_miles': float(self.distance_miles) if self.distance_miles else None,
            'notes': self.notes,
            'started_at': self.started_at.isoformat(),
            'ended_at': self.ended_at.isoformat(),
            'created_at': self.created_at.isoformat()
        }

