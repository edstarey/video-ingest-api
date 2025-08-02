# 🎥 Video Ingest API

A comprehensive video management platform with file upload, processing, and background task management built with FastAPI, Celery, and modern Python technologies.

## ✨ Features

### 🔐 Authentication & User Management
- JWT-based authentication with refresh tokens
- Role-based access control (User, Admin)
- User registration, login, and profile management
- Password reset and email verification

### 🎬 Video Management
- Video metadata CRUD operations
- Public/private video visibility
- Search and filtering capabilities
- Pagination and sorting
- Video status tracking (uploading, processing, completed, failed)

### 📤 File Upload System
- Chunked file uploads for large videos
- S3-compatible storage (AWS S3, MinIO)
- Upload session management with progress tracking
- Multipart upload support
- File validation and integrity checks

### ⚙️ Background Processing
- **Celery** task queue with Redis broker
- **Video Processing**: FFmpeg integration for transcoding
- **Thumbnail Generation**: Automatic thumbnail creation
- **Notifications**: Email and webhook notifications
- **Cleanup Tasks**: Automated maintenance and cleanup
- **Task Monitoring**: Real-time task status and worker monitoring

### 📊 Monitoring & Admin
- Health check endpoints
- System metrics and analytics
- Task queue monitoring with Flower
- Admin dashboard capabilities
- Comprehensive logging and error tracking

## 🚀 Quick Start

### Option 1: Simple Mode (SQLite, No Dependencies)
```bash
# Clone the repository
git clone https://github.com/edstarey/video-ingest-api.git
cd video-ingest-api

# Switch to develop branch for latest features
git checkout develop

# Install dependencies
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run the API
python scripts/run_local_simple.py
```

**Access Points:**
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs

### Option 2: Full Stack with Docker
```bash
# Clone and start all services
git clone https://github.com/edstarey/video-ingest-api.git
cd video-ingest-api
git checkout develop  # Latest development features

# Start all services (API, Database, Redis, S3, Workers)
docker-compose -f docker-compose.dev.yml up
```

**Access Points:**
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- MinIO Console: http://localhost:9001 (admin/admin123)
- Flower (Task Monitor): http://localhost:5555

## 🧪 Test the API

```bash
# Run the test script
python scripts/test_api.py

# Or test manually
curl http://localhost:8000/api/v1/health/database
```

## 📚 API Documentation

### Core Endpoints

#### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh JWT token
- `GET /api/v1/auth/me` - Get current user profile

#### Videos
- `GET /api/v1/videos/` - List videos with pagination
- `POST /api/v1/videos/` - Create new video
- `GET /api/v1/videos/{id}` - Get video details
- `PUT /api/v1/videos/{id}` - Update video
- `DELETE /api/v1/videos/{id}` - Delete video

#### File Uploads
- `POST /api/v1/uploads/initiate` - Start upload session
- `POST /api/v1/uploads/{session_id}/chunk` - Upload file chunk
- `POST /api/v1/uploads/{session_id}/complete` - Complete upload

#### Admin & Monitoring
- `GET /api/v1/users/` - List users (admin)
- `GET /api/v1/tasks/health` - Task system health
- `GET /api/v1/tasks/workers` - Worker statistics
- `GET /api/v1/health/database` - Database health

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │    │   PostgreSQL    │    │      Redis      │
│                 │◄──►│    Database     │    │   (Celery)      │
│  • REST API     │    │                 │    │                 │
│  • Auth & JWT   │    │  • Users        │    │  • Task Queue   │
│  • Validation   │    │  • Videos       │    │  • Results      │
└─────────────────┘    │  • Sessions     │    └─────────────────┘
         │              └─────────────────┘             │
         │                                              │
         ▼                                              ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   File Storage  │    │ Celery Workers  │    │   Monitoring    │
│                 │    │                 │    │                 │
│  • AWS S3       │    │  • Video Proc   │    │  • Flower       │
│  • MinIO        │    │  • Thumbnails   │    │  • Metrics      │
│  • Multipart    │    │  • Notifications│    │  • Health       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🛠️ Technology Stack

- **Backend**: FastAPI, Python 3.9+
- **Database**: PostgreSQL (production), SQLite (development)
- **Task Queue**: Celery with Redis broker
- **File Storage**: AWS S3, MinIO (S3-compatible)
- **Video Processing**: FFmpeg
- **Authentication**: JWT tokens with bcrypt
- **Validation**: Pydantic models
- **Testing**: pytest with 80%+ coverage
- **Containerization**: Docker & Docker Compose

## 📋 Requirements

- Python 3.9+
- PostgreSQL (for production)
- Redis (for background tasks)
- FFmpeg (for video processing)
- AWS S3 or MinIO (for file storage)

## ⚙️ Configuration

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/video_ingest

# Security
SECRET_KEY=your-secret-key-here

# Background Processing
REDIS_URL=redis://localhost:6379/0

# AWS S3
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
S3_BUCKET_NAME=your-bucket-name

# Video Processing
FFMPEG_PATH=/usr/bin/ffmpeg
MAX_VIDEO_SIZE_MB=1000

# Notifications
SMTP_ENABLED=true
SMTP_HOST=smtp.gmail.com
WEBHOOK_URL=https://your-app.com/webhooks
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run specific test categories
pytest -m unit
pytest -m integration
```

**Current Test Coverage: 80%+**

## 📖 Documentation

- [Local Setup Guide](README_LOCAL_SETUP.md)
- [Background Processing](docs/BACKGROUND_PROCESSING.md)
- [API Documentation](http://localhost:8000/docs) (when running)

## 🌿 Git Flow & Branching

This project follows Git Flow branching model:

- **`main`** - Stable production releases
- **`develop`** - Active development branch (default)
- **`feature/*`** - New features (branch from develop)
- **`hotfix/*`** - Critical fixes (branch from main)
- **`release/*`** - Release preparation (branch from develop)

## 🤝 Contributing

1. Fork the repository
2. Clone and switch to develop: `git clone <repo> && cd <repo> && git checkout develop`
3. Create a feature branch: `git checkout -b feature/amazing-feature`
4. Commit your changes: `git commit -m 'Add amazing feature'`
5. Push to your fork: `git push origin feature/amazing-feature`
6. Open a Pull Request to the `develop` branch

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- Celery for robust background task processing
- FFmpeg for video processing capabilities
- The Python community for amazing tools and libraries

---

**Built with ❤️ using FastAPI and modern Python technologies**
