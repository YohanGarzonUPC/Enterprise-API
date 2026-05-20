from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User
from utils import manager_or_admin_required, admin_required, paginate_query, apply_filters, logger

users_bp = Blueprint('users', __name__)

@users_bp.route('/users', methods=['GET'])
@manager_or_admin_required
def get_users():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('limit', 20, type=int)
        
        # Apply filters
        query = User.query
        filters = {
            'search': request.args.get('search'),
        }
        query = apply_filters(query, User, filters)
        
        result = paginate_query(query, page, per_page)
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Failed to fetch users: {str(e)}")
        return jsonify({'error': 'Failed to fetch users', 'details': str(e)}), 500

@users_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    try:
        user = User.query.get_or_404(user_id)
        return jsonify(user.to_dict()), 200
    except Exception as e:
        logger.error(f"Failed to fetch user: {str(e)}")
        return jsonify({'error': 'Failed to fetch user', 'details': str(e)}), 500

@users_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    try:
        current_user_id = get_jwt_identity()
        
        # Allow users to update their own profile or admin to update any user
        if current_user_id != user_id:
            return jsonify({'error': 'Unauthorized to update this user'}), 403
        
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        if 'username' in data:
            # Check if username is already taken by another user
            existing_user = User.query.filter_by(username=data['username']).first()
            if existing_user and existing_user.id != user_id:
                return jsonify({'error': 'Username already exists'}), 400
            user.username = data['username']
        
        if 'email' in data:
            # Check if email is already taken by another user
            existing_user = User.query.filter_by(email=data['email']).first()
            if existing_user and existing_user.id != user_id:
                return jsonify({'error': 'Email already exists'}), 400
            user.email = data['email']
            user.is_verified = False  # Require re-verification for new email
            import secrets
            user.verification_token = secrets.token_urlsafe(32)
        
        if 'password' in data:
            user.set_password(data['password'])
        
        db.session.commit()
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user.to_dict()
        }), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to update user: {str(e)}")
        return jsonify({'error': 'Failed to update user', 'details': str(e)}), 500

@users_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    try:
        current_user_id = get_jwt_identity()
        
        # Prevent admin from deleting themselves
        if current_user_id == user_id:
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        user = User.query.get_or_404(user_id)
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({'message': 'User deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to delete user: {str(e)}")
        return jsonify({'error': 'Failed to delete user', 'details': str(e)}), 500

@users_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get_or_404(current_user_id)
        return jsonify(user.to_dict()), 200
    except Exception as e:
        logger.error(f"Failed to fetch profile: {str(e)}")
        return jsonify({'error': 'Failed to fetch profile', 'details': str(e)}), 500
