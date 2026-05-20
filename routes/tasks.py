from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, Task, Project, User, UserRole, TaskStatus, TaskPriority
from utils import paginate_query, apply_filters, logger

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/tasks', methods=['GET'])
@jwt_required()
def get_tasks():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('limit', 20, type=int)
        
        # Apply filters
        query = Task.query
        filters = {
            'status': request.args.get('status'),
            'priority': request.args.get('priority'),
            'search': request.args.get('search'),
        }
        query = apply_filters(query, Task, filters)
        
        # Filter by user role
        if user.role == UserRole.USER:
            # Users can only see tasks from their own projects or assigned to them
            query = query.filter(
                (Task.project.has(owner_id=current_user_id)) |
                (Task.assigned_to == current_user_id)
            )
        elif user.role == UserRole.MANAGER:
            # Managers can see tasks from their projects or assigned to them
            query = query.filter(
                (Task.project.has(owner_id=current_user_id)) |
                (Task.assigned_to == current_user_id)
            )
        # Admins can see all tasks
        
        result = paginate_query(query, page, per_page)
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Failed to fetch tasks: {str(e)}")
        return jsonify({'error': 'Failed to fetch tasks', 'details': str(e)}), 500

@tasks_bp.route('/tasks', methods=['POST'])
@jwt_required()
def create_task():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        data = request.get_json()
        
        if not data or not data.get('title') or not data.get('project_id'):
            return jsonify({'error': 'Title and project_id are required'}), 400
        
        project = Project.query.get_or_404(data['project_id'])
        
        # Check permissions
        if user.role == UserRole.USER and project.owner_id != current_user_id:
            return jsonify({'error': 'Unauthorized to create tasks in this project'}), 403
        
        task = Task(
            title=data['title'],
            description=data.get('description', ''),
            status=TaskStatus(data.get('status', 'todo')) if data.get('status') else TaskStatus.TODO,
            priority=TaskPriority(data.get('priority', 'medium')) if data.get('priority') else TaskPriority.MEDIUM,
            project_id=data['project_id'],
            assigned_to=data.get('assigned_to')
        )
        
        db.session.add(task)
        db.session.commit()
        
        logger.info(f"User {current_user_id} created task {task.id}")
        return jsonify(task.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create task: {str(e)}")
        return jsonify({'error': 'Failed to create task', 'details': str(e)}), 500

@tasks_bp.route('/tasks/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        task = Task.query.get_or_404(task_id)
        
        # Check permissions
        if user.role == UserRole.USER:
            if task.project.owner_id != current_user_id and task.assigned_to != current_user_id:
                return jsonify({'error': 'Unauthorized'}), 403
        elif user.role == UserRole.MANAGER:
            if task.project.owner_id != current_user_id and task.assigned_to != current_user_id:
                return jsonify({'error': 'Unauthorized'}), 403
        
        return jsonify(task.to_dict()), 200
    except Exception as e:
        logger.error(f"Failed to fetch task: {str(e)}")
        return jsonify({'error': 'Failed to fetch task', 'details': str(e)}), 500

@tasks_bp.route('/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        task = Task.query.get_or_404(task_id)
        data = request.get_json()
        
        # Check permissions
        if user.role == UserRole.USER:
            if task.project.owner_id != current_user_id and task.assigned_to != current_user_id:
                return jsonify({'error': 'Unauthorized'}), 403
        elif user.role == UserRole.MANAGER:
            if task.project.owner_id != current_user_id and task.assigned_to != current_user_id:
                return jsonify({'error': 'Unauthorized'}), 403
        
        if 'title' in data:
            task.title = data['title']
        if 'description' in data:
            task.description = data['description']
        if 'status' in data:
            task.status = TaskStatus(data['status'])
        if 'priority' in data:
            task.priority = TaskPriority(data['priority'])
        if 'assigned_to' in data:
            task.assigned_to = data['assigned_to']
        
        db.session.commit()
        logger.info(f"User {current_user_id} updated task {task_id}")
        return jsonify(task.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to update task: {str(e)}")
        return jsonify({'error': 'Failed to update task', 'details': str(e)}), 500

@tasks_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        task = Task.query.get_or_404(task_id)
        
        # Check permissions
        if user.role == UserRole.USER and task.project.owner_id != current_user_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        db.session.delete(task)
        db.session.commit()
        
        logger.info(f"User {current_user_id} deleted task {task_id}")
        return jsonify({'message': 'Task deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to delete task: {str(e)}")
        return jsonify({'error': 'Failed to delete task', 'details': str(e)}), 500
