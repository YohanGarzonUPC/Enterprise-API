# Enterprise API

![Flask](https://img.shields.io/badge/Flask-2.3.0-red)
![Python](https://img.shields.io/badge/Python-3.8+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

A complete Flask REST API with user authentication, role-based access control, project/task management, file uploads, and advanced features like pagination, filtering, and rate limiting.

## Features

### Authentication & Authorization
- User registration with email verification
- JWT-based authentication (access & refresh tokens)
- Role-based access control (Admin, Manager, User)
- Password hashing with bcrypt
- Password reset via email
- Custom rate limiting for login endpoint

### User Management
- Full CRUD operations for users
- Profile management
- User listing with pagination and search

### Project Management
- Create, read, update, delete projects
- Project owner assignment
- Role-based project visibility
- Pagination and search filtering

### Task Management
- Full CRUD operations for tasks
- Task status tracking (todo, in_progress, done)
- Task priority levels (low, medium, high)
- Task assignment to users
- Filtering by status, priority, and search
- Pagination support

### File Uploads
- Avatar uploads for users
- Document uploads for projects
- Task image uploads
- Secure file storage with validation

### Additional Features
- Request logging with loguru
- CORS enabled for cross-origin requests
- Comprehensive error handling
- Database ORM with SQLAlchemy

## Project Structure

```
Enterprise API/
├── app.py                 # Main application file (configuration & blueprint registration)
├── models.py              # Database models (User, Project, Task)
├── utils.py               # Helper functions and decorators
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── logs/                 # Application logs directory
├── uploads/              # File uploads directory
│   ├── avatars/
│   ├── documents/
│   └── tasks/
└── routes/               # API routes
    ├── __init__.py
    ├── auth.py           # Authentication endpoints
    ├── users.py          # User management endpoints
    ├── projects.py       # Project CRUD endpoints
    ├── tasks.py          # Task CRUD endpoints
    └── uploads.py        # File upload endpoints
```

## Setup

### Option 1: Local Development

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd Enterprise API
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` file with your configuration:
   - `DATABASE_URL` - Database connection string (default: SQLite)
   - `JWT_SECRET_KEY` - Secret key for JWT token signing
   - `JWT_ACCESS_TOKEN_EXPIRES` - Access token expiration time
   - `JWT_REFRESH_TOKEN_EXPIRES` - Refresh token expiration time
   - Email settings (optional, for verification & password reset)

4. **Run the application:**
   ```bash
   python app.py
   ```

The API will be available at `http://localhost:5000`

### Option 2: Docker (Recommended for Production)

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd Enterprise API
   ```

2. **Build and run with Docker Compose:**
   ```bash
   docker-compose up --build
   ```

This will:
- Build the Flask application container
- Start a PostgreSQL database container
- Create necessary volumes for data persistence
- Start the API on `http://localhost:5000`

3. **Stop the containers:**
   ```bash
   docker-compose down
   ```

4. **View logs:**
   ```bash
   docker-compose logs -f
   ```

**Docker Services:**
- `app` - Flask application (port 5000)
- `db` - PostgreSQL database (port 5432)

**Note:** The docker-compose.yml file includes default environment variables. For production, you should:
- Change the JWT_SECRET_KEY to a secure random value
- Configure proper email settings
- Use environment-specific configurations

## API Endpoints

### Authentication

- `POST /register` - Register new user
  ```json
  {
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123",
    "role": "user"  // optional: admin, manager, user (default: user)
  }
  ```

- `POST /login` - User login (rate limited: 10 requests/minute)
  ```json
  {
    "username": "testuser",
    "password": "password123"
  }
  ```
  **Response:**
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user": {
      "id": 1,
      "username": "testuser",
      "email": "test@example.com",
      "role": "user",
      "is_verified": false
    }
  }
  ```

- `POST /logout` - User logout (requires JWT token)

- `POST /refresh` - Refresh access token (requires refresh token)

- `GET /verify-email/<token>` - Verify email address

- `POST /forgot-password` - Request password reset
  ```json
  {
    "email": "test@example.com"
  }
  ```

- `POST /reset-password` - Reset password with token
  ```json
  {
    "token": "reset-token-here",
    "password": "newpassword"
  }
  ```

### User Management (JWT Required)

- `GET /users?page=1&limit=20&search=query` - Get all users (Admin/Manager only)
  - Query params: `page`, `limit`, `search`

- `GET /users/<id>` - Get specific user

- `PUT /users/<id>` - Update user (own profile only)
  ```json
  {
    "username": "newusername",
    "email": "newemail@example.com",
    "password": "newpassword"
  }
  ```

- `DELETE /users/<id>` - Delete user (Admin only)

- `GET /profile` - Get current user profile

### Project Management (JWT Required)

- `GET /projects?page=1&limit=20&search=query` - Get all projects
  - Query params: `page`, `limit`, `search`
  - **Role-based filtering:**
    - Users: Only see their own projects
    - Managers: See their projects and assigned tasks' projects
    - Admins: See all projects

- `POST /projects` - Create new project
  ```json
  {
    "title": "Project Title",
    "description": "Project description"
  }
  ```

- `GET /projects/<id>` - Get specific project

- `PUT /projects/<id>` - Update project
  ```json
  {
    "title": "Updated Title",
    "description": "Updated description"
  }
  ```

- `DELETE /projects/<id>` - Delete project

### Task Management (JWT Required)

- `GET /tasks?page=1&limit=20&status=todo&priority=high&search=query` - Get all tasks
  - Query params: `page`, `limit`, `status`, `priority`, `search`
  - **Status values:** `todo`, `in_progress`, `done`
  - **Priority values:** `low`, `medium`, `high`
  - **Role-based filtering:**
    - Users: See tasks from their projects or assigned to them
    - Managers: See tasks from their projects or assigned to them
    - Admins: See all tasks

- `POST /tasks` - Create new task
  ```json
  {
    "title": "Task Title",
    "description": "Task description",
    "status": "todo",
    "priority": "medium",
    "project_id": 1,
    "assigned_to": 2
  }
  ```

- `GET /tasks/<id>` - Get specific task

- `PUT /tasks/<id>` - Update task
  ```json
  {
    "title": "Updated Title",
    "description": "Updated description",
    "status": "in_progress",
    "priority": "high",
    "assigned_to": 3
  }
  ```

- `DELETE /tasks/<id>` - Delete task

### File Uploads (JWT Required)

- `POST /upload/avatar` - Upload user avatar
  - Content-Type: `multipart/form-data`
  - Field: `file` (image file)

- `POST /upload/document` - Upload project document
  - Content-Type: `multipart/form-data`
  - Field: `file` (document file)

- `POST /upload/task-image` - Upload task image
  - Content-Type: `multipart/form-data`
  - Field: `file` (image file)

- `GET /uploads/<path:filename>` - Serve uploaded file

**Allowed file extensions:** txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx
**Max file size:** 16 MB

## Authentication

All protected endpoints require a JWT token in the Authorization header:
```
Authorization: Bearer <your-jwt-token>
```

### Role-Based Access Control

The API implements three user roles with different permissions:

- **Admin**: Full access to all resources
  - Can view, create, update, delete all users, projects, and tasks
  - Can delete any user account

- **Manager**: Elevated access
  - Can view all users
  - Can manage their own projects and projects they're assigned to
  - Can view tasks from their projects or assigned to them

- **User**: Standard access
  - Can manage their own profile
  - Can only see their own projects and tasks assigned to them
  - Cannot delete other users

## Email Configuration (Optional)

To enable email features, configure the following in your `.env` file:
```
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

For Gmail, you'll need to:
1. Enable 2-factor authentication
2. Generate an App Password
3. Use the App Password in the MAIL_PASSWORD field

## Security Features

- Password hashing with bcrypt
- JWT token authentication with access and refresh tokens
- Token expiration handling
- Custom rate limiting for login endpoint (10 requests/minute)
- Email verification for account activation
- Secure password reset with time-limited tokens (1 hour)
- Role-based access control (RBAC)
- CORS enabled for cross-origin requests
- File upload validation (allowed extensions, size limits)
- Request logging for monitoring

## Database

The application uses SQLAlchemy ORM. Default database is SQLite (`enterprise.db`).

To use a different database, update the `DATABASE_URL` in your `.env` file:
- PostgreSQL: `postgresql://user:password@localhost/dbname`
- MySQL: `mysql://user:password@localhost/dbname`

## Error Handling

The API returns consistent error responses:
```json
{
  "error": "Error message",
  "details": "Additional error details"
}
```

Common HTTP status codes:
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized (missing or invalid token)
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found
- `500` - Internal Server Error

## Usage Examples

### Complete Workflow

1. **Register a new user:**
   ```bash
   curl -X POST http://localhost:5000/register \
     -H "Content-Type: application/json" \
     -d '{"username":"testuser","email":"test@example.com","password":"password123"}'
   ```

2. **Login to get tokens:**
   ```bash
   curl -X POST http://localhost:5000/login \
     -H "Content-Type: application/json" \
     -d '{"username":"testuser","password":"password123"}'
   ```

3. **Create a project (using access token):**
   ```bash
   curl -X POST http://localhost:5000/projects \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
     -d '{"title":"My Project","description":"Project description"}'
   ```

4. **Create a task:**
   ```bash
   curl -X POST http://localhost:5000/tasks \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
     -d '{"title":"Task 1","description":"Task description","status":"todo","priority":"medium","project_id":1}'
   ```

## Postman Collection

A Postman collection with all API endpoints is included in the repository (`Entreprise.postman_collection.json`). Import it into Postman to easily test all endpoints.

**Note:** Replace the placeholder tokens in the collection with your actual tokens from the `/login` endpoint.

## Testing

To test the API, you can use:
- Postman (import the provided collection)
- cURL (see examples above)
- Any HTTP client like Insomnia or REST Client

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License.

## Support

For issues, questions, or suggestions, please open an issue on the repository.
