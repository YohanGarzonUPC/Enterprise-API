from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from loguru import logger
import time
from collections import defaultdict
from models import db, UserRole, TaskStatus, TaskPriority

# Simple rate limiting implementation
rate_limit_storage = defaultdict(list)

def rate_limit(max_requests=10, window_seconds=60):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.remote_addr
            current_time = time.time()
            
            # Clean old requests
            rate_limit_storage[client_ip] = [
                req_time for req_time in rate_limit_storage[client_ip]
                if current_time - req_time < window_seconds
            ]
            
            # Check if rate limit exceeded
            if len(rate_limit_storage[client_ip]) >= max_requests:
                logger.warning(f"Rate limit exceeded for IP: {client_ip}")
                return jsonify({'error': 'Rate limit exceeded. Please try again later.'}), 429
            
            # Add current request
            rate_limit_storage[client_ip].append(current_time)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Role-based access control decorators
def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def decorated_function(*args, **kwargs):
            from models import User
            current_user_id = get_jwt_identity()
            user = User.query.get(current_user_id)
            
            if not user or user.role not in allowed_roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_required(f):
    return role_required(UserRole.ADMIN)(f)

def manager_or_admin_required(f):
    return role_required(UserRole.MANAGER, UserRole.ADMIN)(f)

# Helper functions
def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

def paginate_query(query, page, per_page):
    items = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        'items': [item.to_dict() for item in items.items],
        'total': items.total,
        'pages': items.pages,
        'current_page': page,
        'per_page': per_page,
        'has_next': items.has_next,
        'has_prev': items.has_prev
    }

def apply_filters(query, model, filters):
    # Filtro por status
    if 'status' in filters and filters['status'] and hasattr(model, 'status'):
        query = query.filter(model.status == TaskStatus(filters['status']))
    
    # Filtro por priority
    if 'priority' in filters and filters['priority'] and hasattr(model, 'priority'):
        query = query.filter(model.priority == TaskPriority(filters['priority']))
    
    # Filtro de búsqueda - CORREGIDO
    if 'search' in filters and filters['search'] and filters['search'].strip():
        search_term = f"%{filters['search'].strip()}%"
        conditions = []
        
        # Buscar en todos los campos relevantes (NO usar elif)
        if hasattr(model, 'title'):
            conditions.append(model.title.ilike(search_term))
        if hasattr(model, 'username'):
            conditions.append(model.username.ilike(search_term))
        if hasattr(model, 'email'):
            conditions.append(model.email.ilike(search_term))
        if hasattr(model, 'description'):
            conditions.append(model.description.ilike(search_term))
        
        # Aplicar búsqueda en múltiples campos
        if conditions:
            from sqlalchemy import or_
            query = query.filter(or_(*conditions))
    
    return query

# Request logging middleware
def log_request_info():
    logger.info(f"{request.method} {request.path} - IP: {request.remote_addr}")
