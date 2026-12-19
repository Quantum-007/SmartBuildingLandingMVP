from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity, get_jwt
from datetime import datetime, timedelta
from src.models.database import db
from src.models.user import User, UserRole, OAuthAccount, UserSession
import secrets

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user with email and password"""
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Email and password are required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        # Find user by email
        user = User.query.filter_by(email=email).first()
        
        if not user or not user.check_password(password):
            return jsonify({'error': 'Invalid email or password'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'Account is deactivated'}), 401
        
        # Update last login
        user.last_login = datetime.utcnow()
        user.save()
        
        # Create JWT tokens
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                'email': user.email,
                'role': user.role.value,
                'permissions': get_user_permissions(user)
            }
        )
        refresh_token = create_refresh_token(identity=str(user.id))
        
        # Create session record
        session_token = secrets.token_urlsafe(32)
        user_session = UserSession(
            user_id=user.id,
            session_token=session_token,
            device_info=request.headers.get('User-Agent'),
            ip_address=request.remote_addr,
            expires_at=datetime.utcnow() + timedelta(days=30)
        )
        user_session.save()
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict(),
            'session_token': session_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Login failed', 'details': str(e)}), 500

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user account"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['email', 'password', 'first_name', 'last_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        email = data['email'].lower().strip()
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'User with this email already exists'}), 409
        
        # Create new user
        user = User(
            email=email,
            first_name=data['first_name'].strip(),
            last_name=data['last_name'].strip(),
            phone=data.get('phone'),
            role=UserRole.EMPLOYEE  # Default role
        )
        user.set_password(data['password'])
        user.save()
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        return jsonify({'error': 'Registration failed', 'details': str(e)}), 500

@auth_bp.route('/oauth/<provider>', methods=['POST'])
def oauth_login(provider):
    """OAuth authentication with third-party providers"""
    try:
        data = request.get_json()
        
        if provider not in ['google', 'apple', 'microsoft']:
            return jsonify({'error': 'Unsupported OAuth provider'}), 400
        
        if not data.get('code') or not data.get('redirect_uri'):
            return jsonify({'error': 'Authorization code and redirect URI are required'}), 400
        
        # This would integrate with actual OAuth providers
        # For now, simulate OAuth response
        oauth_user_data = simulate_oauth_response(provider, data['code'])
        
        if not oauth_user_data:
            return jsonify({'error': 'OAuth authentication failed'}), 401
        
        # Find or create user
        oauth_account = OAuthAccount.query.filter_by(
            provider=provider,
            provider_user_id=oauth_user_data['id']
        ).first()
        
        if oauth_account:
            user = oauth_account.user
        else:
            # Create new user from OAuth data
            user = User(
                email=oauth_user_data['email'].lower().strip(),
                first_name=oauth_user_data['given_name'],
                last_name=oauth_user_data['family_name'],
                profile_image_url=oauth_user_data.get('picture'),
                email_verified=True,
                role=UserRole.EMPLOYEE
            )
            user.save()
            
            # Create OAuth account record
            oauth_account = OAuthAccount(
                user_id=user.id,
                provider=provider,
                provider_user_id=oauth_user_data['id'],
                access_token=oauth_user_data.get('access_token'),
                refresh_token=oauth_user_data.get('refresh_token'),
                expires_at=datetime.utcnow() + timedelta(seconds=oauth_user_data.get('expires_in', 3600))
            )
            oauth_account.save()
        
        # Update last login
        user.last_login = datetime.utcnow()
        user.save()
        
        # Create JWT tokens
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                'email': user.email,
                'role': user.role.value,
                'permissions': get_user_permissions(user)
            }
        )
        refresh_token = create_refresh_token(identity=str(user.id))
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict(),
            'oauth_provider': provider
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'OAuth login failed', 'details': str(e)}), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh JWT access token"""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({'error': 'User not found or inactive'}), 401
        
        # Create new access token
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                'email': user.email,
                'role': user.role.value,
                'permissions': get_user_permissions(user)
            }
        )
        
        return jsonify({
            'access_token': access_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Token refresh failed', 'details': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user and invalidate session"""
    try:
        current_user_id = int(get_jwt_identity())
        jti = get_jwt()['jti']  # JWT ID for token blacklisting
        
        # In a production system, you would add the JTI to a blacklist
        # For now, just invalidate any session tokens
        data = request.get_json()
        session_token = data.get('session_token') if data else None
        
        if session_token:
            session = UserSession.query.filter_by(
                user_id=current_user_id,
                session_token=session_token
            ).first()
            if session:
                session.delete()
        
        return jsonify({'message': 'Logged out successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Logout failed', 'details': str(e)}), 500

@auth_bp.route('/facial-recognition', methods=['POST'])
def facial_recognition():
    """Facial recognition authentication"""
    try:
        data = request.get_json()
        
        if not data.get('image') or not data.get('device_id'):
            return jsonify({'error': 'Image data and device ID are required'}), 400
        
        # This would integrate with actual facial recognition systems
        # For now, simulate facial recognition
        recognition_result = simulate_facial_recognition(data['image'], data['device_id'])
        
        if not recognition_result['success']:
            return jsonify({
                'error': 'Facial recognition failed',
                'details': recognition_result['message']
            }), 401
        
        user = User.query.get(recognition_result['user_id'])
        if not user or not user.is_active:
            return jsonify({'error': 'User not found or inactive'}), 401
        
        # Update last login
        user.last_login = datetime.utcnow()
        user.save()
        
        # Create JWT tokens
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                'email': user.email,
                'role': user.role.value,
                'permissions': get_user_permissions(user),
                'auth_method': 'facial_recognition'
            }
        )
        
        return jsonify({
            'access_token': access_token,
            'user': user.to_dict(),
            'confidence': recognition_result['confidence'],
            'device_id': data['device_id']
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Facial recognition failed', 'details': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user information"""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'user': user.to_dict(include_sensitive=True)
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user info', 'details': str(e)}), 500

def get_user_permissions(user):
    """Get user permissions based on role"""
    role_permissions = {
        UserRole.OWNER: [
            'read:all', 'write:all', 'delete:all',
            'manage:users', 'manage:buildings', 'view:financials'
        ],
        UserRole.SUPER: [
            'read:building', 'write:building', 'manage:maintenance',
            'control:devices', 'view:surveillance', 'manage:robots'
        ],
        UserRole.EMPLOYEE: [
            'read:personal', 'write:personal', 'read:building_basic',
            'request:services', 'access:building'
        ],
        UserRole.VISITOR: [
            'read:public', 'book:events'
        ]
    }
    return role_permissions.get(user.role, [])

def simulate_oauth_response(provider, code):
    """Simulate OAuth provider response (replace with actual OAuth integration)"""
    # This would make actual API calls to OAuth providers
    # For demo purposes, return mock data
    mock_responses = {
        'google': {
            'id': 'google_123456789',
            'email': 'user@gmail.com',
            'given_name': 'John',
            'family_name': 'Doe',
            'picture': 'https://example.com/avatar.jpg',
            'access_token': 'mock_access_token',
            'refresh_token': 'mock_refresh_token',
            'expires_in': 3600
        },
        'apple': {
            'id': 'apple_987654321',
            'email': 'user@icloud.com',
            'given_name': 'Jane',
            'family_name': 'Smith',
            'access_token': 'mock_access_token',
            'expires_in': 3600
        },
        'microsoft': {
            'id': 'microsoft_456789123',
            'email': 'user@outlook.com',
            'given_name': 'Bob',
            'family_name': 'Johnson',
            'access_token': 'mock_access_token',
            'refresh_token': 'mock_refresh_token',
            'expires_in': 3600
        }
    }
    return mock_responses.get(provider)

def simulate_facial_recognition(image_data, device_id):
    """Simulate facial recognition (replace with actual facial recognition)"""
    # This would integrate with actual facial recognition systems
    # For demo purposes, return mock success for admin user
    return {
        'success': True,
        'user_id': 1,  # Admin user ID
        'confidence': 0.95,
        'message': 'Face recognized successfully'
    }

