from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_mail import Mail
from flask_cors import CORS
from datetime import timedelta
import os
from dotenv import load_dotenv
from loguru import logger

# Import models and database
from models import db, init_bcrypt

# Import routes
from routes.auth import auth_bp
from routes.users import users_bp
from routes.projects import projects_bp
from routes.tasks import tasks_bp
from routes.uploads import uploads_bp

# Import utilities
from utils import log_request_info

load_dotenv()

# Configure logging
logger.add("logs/app.log", rotation="500 MB", level="INFO", format="{time} | {level} | {message}")

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-here')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///enterprise.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-here')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(seconds=int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600)))
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(seconds=int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 2592000)))

# Email configuration
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() in ['true', 'on', '1']
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')

# File upload configuration
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(f"{app.config['UPLOAD_FOLDER']}/avatars", exist_ok=True)
os.makedirs(f"{app.config['UPLOAD_FOLDER']}/documents", exist_ok=True)
os.makedirs(f"{app.config['UPLOAD_FOLDER']}/tasks", exist_ok=True)
os.makedirs("logs", exist_ok=True)

# Initialize extensions with app
db.init_app(app)
jwt = JWTManager(app)
bcrypt = Bcrypt(app)
mail = Mail(app)

# Initialize bcrypt in models
init_bcrypt(bcrypt)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(users_bp)
app.register_blueprint(projects_bp)
app.register_blueprint(tasks_bp)
app.register_blueprint(uploads_bp)

# Request logging middleware
@app.before_request
def log_request_info():
    from flask import request
    logger.info(f"{request.method} {request.path} - IP: {request.remote_addr}")

# JWT Error handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'error': 'Token has expired'}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({'error': 'Invalid token'}), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({'error': 'Authorization token is required'}), 401

if __name__ == '__main__':
    with app.app_context():
        # Create all tables
        db.create_all()
        logger.info("Database tables created successfully")
        logger.info("Available tables: Users, Projects, Tasks")
    app.run(debug=True)