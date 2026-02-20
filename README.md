# Smart Attendance Management System

A production-ready Django REST API backend for managing student attendance with role-based access control.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Configuration](#configuration)
- [API Endpoints](#api-endpoints)
- [Authentication](#authentication)
- [User Roles](#user-roles)
- [Usage Examples](#usage-examples)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [License](#license)

## Features

- **JWT Authentication**: Secure token-based authentication with role-based access (Student, Teacher, Admin)
- **Course Management**: Create, update, and manage courses with schedules
- **Enrollment System**: Student enrollment with approval workflow
- **Attendance Tracking**: Mark attendance with multiple status types (Present, Absent, Late, Excused)
- **Attendance Analytics**: Calculate attendance percentages, identify low-attendance students
- **Monthly Reports**: Generate detailed monthly attendance reports
- **CSV Export**: Export attendance data in CSV format
- **API Documentation**: Auto-generated Swagger/ReDoc documentation
- **Pagination**: Built-in pagination for all list endpoints
- **Filtering**: Advanced filtering and search capabilities
- **Rate Limiting**: Configurable API rate limiting

## Tech Stack

| Technology | Purpose |
|------------|---------|
| Django 4.2+ | Web framework |
| Django REST Framework | REST API |
| Simple JWT | JWT authentication |
| Django Filter | Filtering and search |
| DRF Spectacular | OpenAPI documentation |
| PostgreSQL | Production database |
| SQLite | Development database |
| Gunicorn | Production WSGI server |
| WhiteNoise | Static file serving |

## Project Structure

```
attendance_system/
|-- manage.py
|-- requirements.txt
|-- pytest.ini
|-- conftest.py
|-- .env.example
|-- .gitignore
|-- README.md
|
|-- attendance_system/          # Project configuration
|   |-- __init__.py
|   |-- settings.py            # Django settings
|   |-- urls.py                # Root URL configuration
|   |-- wsgi.py                # WSGI application
|   |-- asgi.py                # ASGI application
|   |-- exceptions.py          # Custom exception handler
|
|-- accounts/                   # User authentication and management
|   |-- __init__.py
|   |-- apps.py
|   |-- models.py              # Custom User model with roles
|   |-- serializers.py         # User serializers
|   |-- views.py               # Authentication views
|   |-- permissions.py         # Role-based permissions
|   |-- filters.py             # User filters
|   |-- urls.py
|   |-- admin.py
|   |-- signals.py
|   |-- tests.py
|
|-- courses/                    # Course and enrollment management
|   |-- __init__.py
|   |-- apps.py
|   |-- models.py              # Course, CourseSchedule, Enrollment
|   |-- serializers.py         # Course serializers
|   |-- views.py               # Course CRUD views
|   |-- filters.py             # Course filters
|   |-- urls.py
|   |-- admin.py
|   |-- tests.py
|
|-- attendance/                 # Attendance tracking
|   |-- __init__.py
|   |-- apps.py
|   |-- models.py              # AttendanceSession, AttendanceRecord, AttendanceSummary
|   |-- serializers.py         # Attendance serializers
|   |-- views.py               # Attendance marking views
|   |-- utils.py               # Attendance calculations
|   |-- filters.py             # Attendance filters
|   |-- urls.py
|   |-- admin.py
|   |-- tests.py
|
|-- reports/                    # Reports and CSV export
    |-- __init__.py
    |-- apps.py
    |-- views.py               # Report and export views
    |-- utils.py               # CSV generation utilities
    |-- urls.py
    |-- tests.py
```

## Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- PostgreSQL (for production) or SQLite (for development)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/attendance-system.git
cd attendance-system
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

```bash
cp .env.example .env
```

Edit the `.env` file with your settings:

```
SECRET_KEY=your-super-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

### Step 5: Run Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 6: Create Superuser

```bash
python manage.py createsuperuser
```

### Step 7: Run Development Server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | Required |
| `DEBUG` | Debug mode | `False` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1` |
| `DB_ENGINE` | Database engine | `django.db.backends.sqlite3` |
| `DB_NAME` | Database name | `db.sqlite3` |
| `DB_USER` | Database user | Empty |
| `DB_PASSWORD` | Database password | Empty |
| `DB_HOST` | Database host | Empty |
| `DB_PORT` | Database port | Empty |
| `JWT_ACCESS_TOKEN_LIFETIME` | Access token lifetime (minutes) | `60` |
| `JWT_REFRESH_TOKEN_LIFETIME` | Refresh token lifetime (days) | `7` |
| `CORS_ALLOWED_ORIGINS` | CORS allowed origins | `http://localhost:3000` |

### PostgreSQL Configuration (Production)

```
DB_ENGINE=django.db.backends.postgresql
DB_NAME=attendance_db
DB_USER=attendance_user
DB_PASSWORD=your-secure-password
DB_HOST=localhost
DB_PORT=5432
```

## API Endpoints

### Authentication

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/api/v1/auth/register/` | User registration | Public |
| POST | `/api/v1/auth/login/` | Login (get JWT tokens) | Public |
| POST | `/api/v1/auth/token/refresh/` | Refresh access token | Public |
| POST | `/api/v1/auth/logout/` | Logout (blacklist token) | Authenticated |
| PUT | `/api/v1/auth/change-password/` | Change password | Authenticated |
| GET/PUT | `/api/v1/profile/` | User profile | Authenticated |

### User Management

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/users/` | List all users | Teacher/Admin |
| GET/PUT/DELETE | `/api/v1/users/{id}/` | User details | Admin |
| GET | `/api/v1/teachers/` | List teachers | Authenticated |
| GET | `/api/v1/students/` | List students | Teacher/Admin |

### Course Management

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/courses/` | List courses | Authenticated |
| POST | `/api/v1/courses/` | Create course | Teacher/Admin |
| GET | `/api/v1/courses/{id}/` | Course details | Authenticated |
| PUT/PATCH | `/api/v1/courses/{id}/` | Update course | Course Teacher/Admin |
| DELETE | `/api/v1/courses/{id}/` | Archive course | Course Teacher/Admin |
| GET | `/api/v1/courses/{id}/students/` | List enrolled students | Teacher/Admin |
| POST | `/api/v1/courses/{id}/self-enroll/` | Self-enroll in course | Student |
| GET | `/api/v1/my-courses/` | Current user's courses | Authenticated |

### Enrollment Management

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/enrollments/` | List enrollments | Authenticated |
| POST | `/api/v1/enrollments/` | Create enrollment | Teacher/Admin |
| GET | `/api/v1/enrollments/{id}/` | Enrollment details | Authenticated |
| PUT/PATCH | `/api/v1/enrollments/{id}/` | Update enrollment | Teacher/Admin |
| DELETE | `/api/v1/enrollments/{id}/` | Drop enrollment | Teacher/Admin |
| POST | `/api/v1/enrollments/bulk/` | Bulk enroll students | Teacher/Admin |

### Attendance Management

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/attendance/sessions/` | List attendance sessions | Authenticated |
| POST | `/api/v1/attendance/sessions/` | Create session | Teacher/Admin |
| GET | `/api/v1/attendance/sessions/{id}/` | Session details | Authenticated |
| PUT/PATCH | `/api/v1/attendance/sessions/{id}/` | Update session | Teacher/Admin |
| DELETE | `/api/v1/attendance/sessions/{id}/` | Delete session | Teacher/Admin |
| POST | `/api/v1/attendance/sessions/{id}/close/` | Close session | Teacher/Admin |
| POST | `/api/v1/attendance/sessions/{id}/mark/` | Mark single attendance | Teacher/Admin |
| POST | `/api/v1/attendance/mark-bulk/` | Bulk mark attendance | Teacher/Admin |
| POST | `/api/v1/attendance/quick-mark/` | Quick attendance marking | Teacher/Admin |
| GET | `/api/v1/attendance/records/` | List attendance records | Authenticated |
| GET | `/api/v1/attendance/my-attendance/` | Student's own attendance | Student |

### Statistics and Analytics

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/attendance/courses/{id}/stats/` | Course attendance stats | Authenticated |
| GET | `/api/v1/attendance/courses/{id}/attendance/` | Student course attendance | Authenticated |
| GET | `/api/v1/attendance/courses/{id}/students/{id}/` | Specific student attendance | Teacher/Admin |
| GET | `/api/v1/attendance/courses/{id}/low-attendance/` | Low attendance students | Teacher/Admin |
| GET | `/api/v1/attendance/courses/{id}/trends/` | Attendance trends | Teacher/Admin |
| GET | `/api/v1/attendance/summaries/` | Attendance summaries | Authenticated |

### Reports and Export

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/api/v1/reports/dashboard/` | Dashboard statistics | Authenticated |
| GET | `/api/v1/reports/courses/{id}/monthly/` | Monthly report (JSON) | Authenticated |
| GET | `/api/v1/reports/courses/{id}/weekly/` | Weekly report (JSON) | Teacher/Admin |
| GET | `/api/v1/reports/export/courses/{id}/attendance/` | Export course attendance (CSV) | Teacher/Admin |
| GET | `/api/v1/reports/export/courses/{id}/monthly/` | Export monthly report (CSV) | Teacher/Admin |
| GET | `/api/v1/reports/export/courses/{id}/low-attendance/` | Export low attendance (CSV) | Teacher/Admin |
| GET | `/api/v1/reports/export/sessions/{id}/` | Export session attendance (CSV) | Teacher/Admin |
| GET | `/api/v1/reports/export/my-attendance/` | Export own attendance (CSV) | Student |

### API Documentation

| Endpoint | Description |
|----------|-------------|
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc documentation |
| `/api/schema/` | OpenAPI schema (JSON) |

## Authentication

The API uses JWT (JSON Web Tokens) for authentication.

### Obtaining Tokens

```bash
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password123"}'
```

Response:

```json
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "user": {
        "id": 1,
        "email": "user@example.com",
        "full_name": "John Doe",
        "role": "teacher",
        "is_verified": true
    }
}
```

### Using the Token

Include the access token in the Authorization header:

```bash
curl -H "Authorization: Bearer <access_token>" \
  http://localhost:8000/api/v1/profile/
```

### Refreshing Tokens

```bash
curl -X POST http://localhost:8000/api/v1/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "<refresh_token>"}'
```

## User Roles

### Student

- View enrolled courses
- View own attendance records
- Export own attendance reports
- Self-enroll in courses (pending approval)

### Teacher

- Manage own courses
- Create attendance sessions
- Mark attendance for students
- View enrolled students
- Generate reports for own courses
- Export attendance data
- Approve/manage enrollments

### Admin

- Full access to all features
- Manage all users
- Manage all courses
- View all attendance data
- System-wide reports and analytics

## Usage Examples

### Register a New Teacher

```bash
curl -X POST http://localhost:8000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "teacher@example.com",
    "password": "SecurePass123!",
    "password_confirm": "SecurePass123!",
    "first_name": "John",
    "last_name": "Doe",
    "role": "teacher",
    "employee_id": "EMP001"
  }'
```

### Create a Course

```bash
curl -X POST http://localhost:8000/api/v1/courses/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "code": "CS101",
    "name": "Introduction to Computer Science",
    "description": "Fundamental concepts of programming",
    "teacher": 1,
    "credits": 3,
    "max_students": 30
  }'
```

### Mark Bulk Attendance

```bash
curl -X POST http://localhost:8000/api/v1/attendance/mark-bulk/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": 1,
    "attendance": [
      {"student_id": "1", "status": "present"},
      {"student_id": "2", "status": "absent"},
      {"student_id": "3", "status": "late", "minutes_late": "15"},
      {"student_id": "4", "status": "excused", "remarks": "Medical leave"}
    ]
  }'
```

### Quick Attendance Marking

```bash
curl -X POST http://localhost:8000/api/v1/attendance/quick-mark/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "course_id": 1,
    "date": "2024-01-15",
    "present_student_ids": [1, 2, 3],
    "late_student_ids": [4],
    "excused_student_ids": [5]
  }'
```

Note: Students not included in any list are automatically marked as absent.

### Export Monthly Report

```bash
curl -H "Authorization: Bearer <access_token>" \
  "http://localhost:8000/api/v1/reports/export/courses/1/monthly/?year=2024&month=1" \
  -o monthly_report.csv
```

### Get Low Attendance Students

```bash
curl -H "Authorization: Bearer <access_token>" \
  "http://localhost:8000/api/v1/attendance/courses/1/low-attendance/?threshold=75"
```

## Running Tests

### Run All Tests

```bash
pytest
```

### Run Tests with Coverage

```bash
pytest --cov=. --cov-report=html
```

### Run Specific App Tests

```bash
pytest accounts/tests.py
pytest courses/tests.py
pytest attendance/tests.py
pytest reports/tests.py
```

## Deployment

### Production Checklist

1. Set `DEBUG=False` in environment variables
2. Generate a strong `SECRET_KEY`
3. Configure PostgreSQL database
4. Set appropriate `ALLOWED_HOSTS`
5. Configure CORS origins
6. Enable HTTPS with `SECURE_SSL_REDIRECT=True`
7. Collect static files

### Collect Static Files

```bash
python manage.py collectstatic
```

### Run with Gunicorn

```bash
gunicorn attendance_system.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

### Docker Deployment (Optional)

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "attendance_system.wsgi:application", "--bind", "0.0.0.0:8000"]
```

### Environment Variables for Production

```bash
SECRET_KEY=<strong-random-key>
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DB_ENGINE=django.db.backends.postgresql
DB_NAME=attendance_db
DB_USER=db_user
DB_PASSWORD=secure_password
DB_HOST=db_host
DB_PORT=5432
SECURE_SSL_REDIRECT=True
CORS_ALLOWED_ORIGINS=https://yourfrontend.com
```

## Database Models

### User Model

| Field | Type | Description |
|-------|------|-------------|
| email | EmailField | Unique email (username) |
| first_name | CharField | First name |
| last_name | CharField | Last name |
| role | CharField | student/teacher/admin |
| student_id | CharField | Student identifier |
| employee_id | CharField | Teacher identifier |
| department | CharField | Department name |
| is_active | BooleanField | Active status |
| is_verified | BooleanField | Email verified |

### Course Model

| Field | Type | Description |
|-------|------|-------------|
| code | CharField | Unique course code |
| name | CharField | Course name |
| description | TextField | Course description |
| teacher | ForeignKey | Assigned teacher |
| credits | IntegerField | Credit hours |
| max_students | IntegerField | Maximum enrollment |
| status | CharField | active/inactive/completed/archived |
| start_date | DateField | Course start date |
| end_date | DateField | Course end date |

### Enrollment Model

| Field | Type | Description |
|-------|------|-------------|
| student | ForeignKey | Enrolled student |
| course | ForeignKey | Course |
| status | CharField | pending/active/dropped/completed |
| enrolled_at | DateTimeField | Enrollment date |
| grade | CharField | Final grade |

### AttendanceSession Model

| Field | Type | Description |
|-------|------|-------------|
| course | ForeignKey | Associated course |
| date | DateField | Session date |
| start_time | TimeField | Session start time |
| end_time | TimeField | Session end time |
| topic | CharField | Lecture topic |
| is_open | BooleanField | Can mark attendance |
| created_by | ForeignKey | Session creator |

### AttendanceRecord Model

| Field | Type | Description |
|-------|------|-------------|
| session | ForeignKey | Attendance session |
| student | ForeignKey | Student |
| status | CharField | present/absent/late/excused |
| marked_at | DateTimeField | When marked |
| marked_by | ForeignKey | Who marked |
| remarks | CharField | Additional notes |
| minutes_late | IntegerField | Minutes late (if late) |

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Create a Pull Request

## License

This project is licensed under the MIT License. See the LICENSE file for details.

## Support

For support, please open an issue in the GitHub repository or contact the maintainers.
