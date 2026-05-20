from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Project, User, UserRole
from utils import paginate_query, apply_filters, logger

projects_bp = Blueprint('projects', __name__)

@projects_bp.route('/projects', methods=['GET'])
@jwt_required()
def get_projects():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('limit', 20, type=int)
        
        # Apply filters
        query = Project.query
        filters = {
            'search': request.args.get('search'),
        }
        query = apply_filters(query, Project, filters)
        
        # Filter by user role
        if user.role == UserRole.USER:
            # Users can only see their own projects
            query = query.filter_by(owner_id=current_user_id)
        elif user.role == UserRole.MANAGER:
            # Managers can see their own projects and projects they're assigned to
            query = query.filter(
                (Project.owner_id == current_user_id) |
                (Project.tasks.any(assigned_to=current_user_id))
            )
        # Admins can see all projects
        
        result = paginate_query(query, page, per_page)
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Failed to fetch projects: {str(e)}")
        return jsonify({'error': 'Failed to fetch projects', 'details': str(e)}), 500

@projects_bp.route('/projects', methods=['POST'])
@jwt_required()
def create_project():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('title'):
            return jsonify({'error': 'Title is required'}), 400
        
        project = Project(
            title=data['title'],
            description=data.get('description', ''),
            owner_id=current_user_id
        )
        
        db.session.add(project)
        db.session.commit()
        
        logger.info(f"User {current_user_id} created project {project.id}")
        return jsonify(project.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create project: {str(e)}")
        return jsonify({'error': 'Failed to create project', 'details': str(e)}), 500

@projects_bp.route('/projects/<int:project_id>', methods=['GET'])
@jwt_required()
def get_project(project_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        project = Project.query.get_or_404(project_id)
        
        # Check permissions
        if user.role == UserRole.USER and project.owner_id != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        return jsonify(project.to_dict()), 200
    except Exception as e:
        logger.error(f"Failed to fetch project: {str(e)}")
        return jsonify({'error': 'Failed to fetch project', 'details': str(e)}), 500

@projects_bp.route('/projects/<int:project_id>', methods=['PUT'])
@jwt_required()
def update_project(project_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        project = Project.query.get_or_404(project_id)
        data = request.get_json()
        
        # Check permissions
        if user.role == UserRole.USER and project.owner_id != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        if 'title' in data:
            project.title = data['title']
        if 'description' in data:
            project.description = data['description']
        
        db.session.commit()
        logger.info(f"User {current_user_id} updated project {project_id}")
        return jsonify(project.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to update project: {str(e)}")
        return jsonify({'error': 'Failed to update project', 'details': str(e)}), 500

@projects_bp.route('/projects/<int:project_id>', methods=['DELETE'])
@jwt_required()
def delete_project(project_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        project = Project.query.get_or_404(project_id)
        
        # Check permissions
        if user.role == UserRole.USER and project.owner_id != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        db.session.delete(project)
        db.session.commit()
        
        logger.info(f"User {current_user_id} deleted project {project_id}")
        return jsonify({'message': 'Project deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to delete project: {str(e)}")
        return jsonify({'error': 'Failed to delete project', 'details': str(e)}), 500
