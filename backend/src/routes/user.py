from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from src.models.database import db
from src.models.user import User, UserRole
from datetime import datetime, timedelta

user_bp = Blueprint('user', __name__)

def require_permission(permission):
    """Decorator to check user permissions"""
    def decorator(f):
        def decorated_function(*args, **kwargs):
            current_user_id = int(get_jwt_identity())
            user = User.query.get(current_user_id)
            
            if not user or not user.has_permission(permission):
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        decorated_function.__name__ = f.__name__
        return decorated_function
    return decorator

@user_bp.route('/users', methods=['GET'])
@jwt_required()
@require_permission('read:all')
def get_users():
    """Get list of users with pagination and filtering"""
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 20, type=int)
        role = request.args.get('role')
        search = request.args.get('search')
        is_active = request.args.get('is_active')
        
        # Build query
        query = User.query
        
        if role:
            try:
                role_enum = UserRole(role)
                query = query.filter_by(role=role_enum)
            except ValueError:
                return jsonify({'error': 'Invalid role'}), 400
        
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                db.or_(
                    User.first_name.ilike(search_term),
                    User.last_name.ilike(search_term),
                    User.email.ilike(search_term)
                )
            )
        
        if is_active is not None:
            active_filter = is_active.lower() == 'true'
            query = query.filter_by(is_active=active_filter)
        
        # Paginate results
        pagination = query.paginate(
            page=page, 
            per_page=limit, 
            error_out=False
        )
        
        users = [user.to_dict() for user in pagination.items]
        
        return jsonify({
            'users': users,
            'pagination': {
                'page': page,
                'pages': pagination.pages,
                'per_page': limit,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get users', 'details': str(e)}), 500

@user_bp.route('/users', methods=['POST'])
@jwt_required()
@require_permission('manage:users')
def create_user():
    """Create a new user (admin only)"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['email', 'first_name', 'last_name', 'role']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        email = data['email'].lower().strip()
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'User with this email already exists'}), 409
        
        # Validate role
        try:
            role = UserRole(data['role'])
        except ValueError:
            return jsonify({'error': 'Invalid role'}), 400
        
        # Create new user
        user = User(
            email=email,
            first_name=data['first_name'].strip(),
            last_name=data['last_name'].strip(),
            phone=data.get('phone'),
            role=role,
            is_active=data.get('is_active', True),
            email_verified=data.get('email_verified', False)
        )
        
        # Set password if provided
        if data.get('password'):
            user.set_password(data['password'])
        
        user.save()
        
        return jsonify({
            'message': 'User created successfully',
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': 'Failed to create user', 'details': str(e)}), 500

@user_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    """Get user details by ID"""
    try:
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)
        
        # Users can view their own profile, or admins can view any profile
        if user_id != current_user_id and not current_user.has_permission('read:all'):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        user = User.query.get_or_404(user_id)
        
        # Include sensitive data only for the user themselves or admins
        include_sensitive = (user_id == current_user_id or current_user.has_permission('read:all'))
        
        return jsonify({
            'user': user.to_dict(include_sensitive=include_sensitive)
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user', 'details': str(e)}), 500

@user_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """Update user information"""
    try:
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)
        
        # Users can update their own profile, or admins can update any profile
        if user_id != current_user_id and not current_user.has_permission('manage:users'):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        # Update allowed fields
        if 'first_name' in data:
            user.first_name = data['first_name'].strip()
        if 'last_name' in data:
            user.last_name = data['last_name'].strip()
        if 'phone' in data:
            user.phone = data['phone']
        if 'profile_image_url' in data:
            user.profile_image_url = data['profile_image_url']
        
        # Only admins can update role and status
        if current_user.has_permission('manage:users'):
            if 'role' in data:
                try:
                    user.role = UserRole(data['role'])
                except ValueError:
                    return jsonify({'error': 'Invalid role'}), 400
            
            if 'is_active' in data:
                user.is_active = data['is_active']
            
            if 'email_verified' in data:
                user.email_verified = data['email_verified']
        
        # Update password if provided
        if 'password' in data and data['password']:
            user.set_password(data['password'])
        
        user.save()
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to update user', 'details': str(e)}), 500

@user_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
@require_permission('manage:users')
def delete_user(user_id):
    """Deactivate user account (soft delete)"""
    try:
        current_user_id = int(get_jwt_identity())
        
        # Prevent self-deletion
        if user_id == current_user_id:
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        user = User.query.get_or_404(user_id)
        
        # Soft delete by deactivating
        user.is_active = False
        user.save()
        
        return jsonify({
            'message': 'User deactivated successfully'
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to delete user', 'details': str(e)}), 500

@user_bp.route('/users/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user profile"""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get_or_404(current_user_id)
        
        return jsonify({
            'user': user.to_dict(include_sensitive=True)
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user profile', 'details': str(e)}), 500

@user_bp.route('/users/me', methods=['PUT'])
@jwt_required()
def update_current_user():
    """Update current user profile"""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get_or_404(current_user_id)
        data = request.get_json()
        
        # Update allowed fields
        if 'first_name' in data:
            user.first_name = data['first_name'].strip()
        if 'last_name' in data:
            user.last_name = data['last_name'].strip()
        if 'phone' in data:
            user.phone = data['phone']
        if 'profile_image_url' in data:
            user.profile_image_url = data['profile_image_url']
        
        # Update password if provided
        if 'password' in data and data['password']:
            if not data.get('current_password'):
                return jsonify({'error': 'Current password is required to change password'}), 400
            
            if not user.check_password(data['current_password']):
                return jsonify({'error': 'Current password is incorrect'}), 400
            
            user.set_password(data['password'])
        
        user.save()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict(include_sensitive=True)
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to update profile', 'details': str(e)}), 500

@user_bp.route('/users/stats', methods=['GET'])
@jwt_required()
@require_permission('read:all')
def get_user_stats():
    """Get user statistics (admin only)"""
    try:
        stats = {
            'total_users': User.query.count(),
            'active_users': User.query.filter_by(is_active=True).count(),
            'inactive_users': User.query.filter_by(is_active=False).count(),
            'verified_users': User.query.filter_by(email_verified=True).count(),
            'by_role': {}
        }
        
        # Count users by role
        for role in UserRole:
            count = User.query.filter_by(role=role).count()
            stats['by_role'][role.value] = count
        
        # Recent registrations (last 30 days)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        stats['recent_registrations'] = User.query.filter(
            User.created_at >= thirty_days_ago
        ).count()
        
        return jsonify(stats), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user stats', 'details': str(e)}), 500
