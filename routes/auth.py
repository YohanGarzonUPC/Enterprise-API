from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity
from datetime import datetime, timedelta
import secrets
from models import db, User, UserRole
from utils import rate_limit, logger
from flask_mail import Message, Mail

auth_bp = Blueprint('auth', __name__)

def send_verification_email(user, app):
    if not app.config.get('MAIL_USERNAME') or not app.config.get('MAIL_PASSWORD'):
        return
    
    msg = Message(
        'Verify your email',
        sender=app.config['MAIL_USERNAME'],
        recipients=[user.email]
    )
    msg.body = f'''Please verify your email by clicking the following link:
{request.host_url}verify-email/{user.verification_token}

If you did not request this verification, please ignore this email.
'''
    mail = Mail(app)
    mail.send(msg)

def send_password_reset_email(user, app):
    if not app.config.get('MAIL_USERNAME') or not app.config.get('MAIL_PASSWORD'):
        return
    
    msg = Message(
        'Reset your password',
        sender=app.config['MAIL_USERNAME'],
        recipients=[user.email]
    )
    msg.body = f'''To reset your password, click the following link:
{request.host_url}reset-password/{user.reset_token}

This link will expire in 1 hour.
If you did not request this password reset, please ignore this email.
'''
    mail = Mail(app)
    mail.send(msg)

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Username, email, and password are required'}), 400
        
        # Check if user already exists
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already exists'}), 400
        
        # Create new user
        role = UserRole.USER  # Default role
        if 'role' in data:
            try:
                role = UserRole(data['role'])
            except ValueError:
                return jsonify({'error': 'Invalid role. Must be admin, manager, or user'}), 400
        
        user = User(
            username=data['username'],
            email=data['email'],
            role=role,
            verification_token=secrets.token_urlsafe(32)
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        # Send verification email (optional)
        from flask import current_app
        if current_app.config.get('MAIL_USERNAME') and current_app.config.get('MAIL_PASSWORD'):
            try:
                send_verification_email(user, current_app)
            except Exception as e:
                print(f"Failed to send verification email: {e}")
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict(),
            'verification_required': not user.is_verified
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Registration failed: {str(e)}")
        return jsonify({'error': 'Registration failed', 'details': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
@rate_limit(max_requests=10, window_seconds=60)
def login():
    try:
        start_time = datetime.utcnow()
        data = request.get_json()
        
        if not data or not data.get('username') or not data.get('password'):
            logger.warning(f"Login attempt missing credentials from IP: {request.remote_addr}")
            return jsonify({'error': 'Username and password are required'}), 400
        
        user = User.query.filter_by(username=data['username']).first()
        
        if not user or not user.check_password(data['password']):
            logger.warning(f"Failed login attempt for username: {data['username']} from IP: {request.remote_addr}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        if not user.is_verified:
            return jsonify({'error': 'Email not verified', 'verification_required': True}), 401
        
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        response_time = (datetime.utcnow() - start_time).total_seconds()
        logger.info(f"User {user.username} logged in successfully - Response time: {response_time:.3f}s")
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Login failed', 'details': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    try:
        return jsonify({'message': 'Successfully logged out'}), 200
    except Exception as e:
        return jsonify({'error': 'Logout failed', 'details': str(e)}), 500

@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    try:
        from flask_jwt_extended import jwt_required
        @jwt_required(refresh=True)
        def _refresh():
            current_user_id = get_jwt_identity()
            new_token = create_access_token(identity=current_user_id)
            return jsonify({'access_token': new_token}), 200
        return _refresh()
    except Exception as e:
        return jsonify({'error': 'Token refresh failed', 'details': str(e)}), 500

@auth_bp.route('/verify-email/<token>', methods=['GET'])
def verify_email(token):
    try:
        user = User.query.filter_by(verification_token=token).first()
        
        if not user:
            return jsonify({'error': 'Invalid verification token'}), 400
        
        user.is_verified = True
        user.verification_token = None
        db.session.commit()
        
        return jsonify({'message': 'Email verified successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Email verification failed', 'details': str(e)}), 500

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    try:
        data = request.get_json()
        
        if not data or not data.get('email'):
            return jsonify({'error': 'Email is required'}), 400
        
        user = User.query.filter_by(email=data['email']).first()
        
        if not user:
            return jsonify({'error': 'Email not found'}), 404
        
        # Generate reset token
        user.reset_token = secrets.token_urlsafe(32)
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        db.session.commit()
        
        # Send reset email
        from flask import current_app
        if current_app.config.get('MAIL_USERNAME') and current_app.config.get('MAIL_PASSWORD'):
            try:
                send_password_reset_email(user, current_app)
            except Exception as e:
                print(f"Failed to send password reset email: {e}")
        
        return jsonify({'message': 'Password reset email sent'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Password reset request failed', 'details': str(e)}), 500

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    try:
        data = request.get_json()
        
        if not data or not data.get('token') or not data.get('password'):
            return jsonify({'error': 'Token and password are required'}), 400
        
        user = User.query.filter_by(reset_token=data['token']).first()
        
        if not user or not user.reset_token_expires or user.reset_token_expires < datetime.utcnow():
            return jsonify({'error': 'Invalid or expired reset token'}), 400
        
        user.set_password(data['password'])
        user.reset_token = None
        user.reset_token_expires = None
        db.session.commit()
        
        return jsonify({'message': 'Password reset successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Password reset failed', 'details': str(e)}), 500
