from src.models.database import db, BaseModel
from werkzeug.security import generate_password_hash, check_password_hash
import enum


class UserRole(enum.Enum):
    OWNER = 'owner'
    SUPER = 'super'
    EMPLOYEE = 'employee'
    VISITOR = 'visitor'


class User(BaseModel):
    __tablename__ = 'users'

    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255))
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(30))
    role = db.Column(db.Enum(UserRole), nullable=False, default=UserRole.EMPLOYEE)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    profile_image_url = db.Column(db.String(500))
    last_login = db.Column(db.DateTime)

    oauth_accounts = db.relationship('OAuthAccount', backref='user', lazy=True, cascade='all, delete-orphan')
    sessions = db.relationship('UserSession', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def has_permission(self, permission):
        role_permissions = {
            UserRole.OWNER: {
                'read:all', 'write:all', 'delete:all',
                'manage:users', 'manage:buildings', 'view:financials',
                'manage:energy', 'manage:microgrid'
            },
            UserRole.SUPER: {
                'read:building', 'write:building', 'manage:maintenance',
                'control:devices', 'view:surveillance', 'manage:robots',
                'manage:energy', 'manage:microgrid'
            },
            UserRole.EMPLOYEE: {
                'read:personal', 'write:personal', 'read:building_basic',
                'request:services', 'access:building'
            },
            UserRole.VISITOR: {
                'read:public', 'book:events'
            }
        }
        return permission in role_permissions.get(self.role, set())

    def to_dict(self, include_sensitive=False):
        data = {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role.value if self.role else None,
            'is_active': self.is_active,
            'email_verified': self.email_verified,
            'profile_image_url': self.profile_image_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        if include_sensitive:
            data.update({
                'phone': self.phone,
                'last_login': self.last_login.isoformat() if self.last_login else None
            })
        return data


class OAuthAccount(BaseModel):
    __tablename__ = 'oauth_accounts'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    provider = db.Column(db.String(50), nullable=False)
    provider_user_id = db.Column(db.String(255), nullable=False)
    access_token = db.Column(db.Text)
    refresh_token = db.Column(db.Text)
    expires_at = db.Column(db.DateTime)

    __table_args__ = (
        db.UniqueConstraint('provider', 'provider_user_id', name='uq_oauth_provider_user'),
    )


class UserSession(BaseModel):
    __tablename__ = 'user_sessions'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_token = db.Column(db.String(255), unique=True, nullable=False)
    device_info = db.Column(db.String(500))
    ip_address = db.Column(db.String(45))
    expires_at = db.Column(db.DateTime, nullable=False)
