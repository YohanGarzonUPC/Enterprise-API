from flask import Blueprint, request, jsonify, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
import uuid
from utils import allowed_file, logger

uploads_bp = Blueprint('uploads', __name__)

ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx'}

@uploads_bp.route('/upload/avatar', methods=['POST'])
@jwt_required()
def upload_avatar():
    try:
        current_user_id = get_jwt_identity()
        from flask import current_app
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename, ALLOWED_EXTENSIONS):
            return jsonify({'error': 'File type not allowed'}), 400
        
        filename = secure_filename(f"{current_user_id}_{uuid.uuid4().hex[:8]}_{file.filename}")
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars', filename)
        file.save(file_path)
        
        logger.info(f"User {current_user_id} uploaded avatar {filename}")
        return jsonify({'filename': filename, 'path': f'/uploads/avatars/{filename}'}), 200
    except Exception as e:
        logger.error(f"Failed to upload avatar: {str(e)}")
        return jsonify({'error': 'Failed to upload avatar', 'details': str(e)}), 500

@uploads_bp.route('/upload/document', methods=['POST'])
@jwt_required()
def upload_document():
    try:
        current_user_id = get_jwt_identity()
        from flask import current_app
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename, ALLOWED_EXTENSIONS):
            return jsonify({'error': 'File type not allowed'}), 400
        
        filename = secure_filename(f"{current_user_id}_{uuid.uuid4().hex[:8]}_{file.filename}")
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'documents', filename)
        file.save(file_path)
        
        logger.info(f"User {current_user_id} uploaded document {filename}")
        return jsonify({'filename': filename, 'path': f'/uploads/documents/{filename}'}), 200
    except Exception as e:
        logger.error(f"Failed to upload document: {str(e)}")
        return jsonify({'error': 'Failed to upload document', 'details': str(e)}), 500

@uploads_bp.route('/upload/task-image', methods=['POST'])
@jwt_required()
def upload_task_image():
    try:
        current_user_id = get_jwt_identity()
        from flask import current_app
        
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename, ALLOWED_EXTENSIONS):
            return jsonify({'error': 'File type not allowed'}), 400
        
        filename = secure_filename(f"{current_user_id}_{uuid.uuid4().hex[:8]}_{file.filename}")
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'tasks', filename)
        file.save(file_path)
        
        logger.info(f"User {current_user_id} uploaded task image {filename}")
        return jsonify({'filename': filename, 'path': f'/uploads/tasks/{filename}'}), 200
    except Exception as e:
        logger.error(f"Failed to upload task image: {str(e)}")
        return jsonify({'error': 'Failed to upload task image', 'details': str(e)}), 500

@uploads_bp.route('/uploads/<path:filename>')
def uploaded_file(filename):
    try:
        from flask import current_app
        return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)
    except Exception as e:
        logger.error(f"Failed to serve file: {str(e)}")
        return jsonify({'error': 'File not found'}), 404
