# 🚀 Running the Video Ingest API Locally

This guide shows you how to run the Video Ingest API locally with different configurations.

## ✅ **Currently Running**

The API is currently running at:
- **API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health/database

## 🎯 **Quick Start Options**

### **Option 1: Simple Mode (Currently Running)**
✅ **API Only with SQLite** - No external dependencies

```bash
# Already running! Access at:
# http://localhost:8000/docs

# To restart:
python scripts/run_local_simple.py
```

**Features:**
- ✅ Full REST API
- ✅ SQLite database (auto-created)
- ✅ Authentication & JWT tokens
- ✅ User management
- ✅ Video metadata management
- ❌ File uploads (no S3)
- ❌ Background processing (no Redis)
- ❌ Email notifications

### **Option 2: Full Stack with Docker**
🐳 **Complete system with all features**

```bash
# Install Docker Desktop first, then:
docker-compose -f docker-compose.dev.yml up

# Or run in background:
docker-compose -f docker-compose.dev.yml up -d
```

**Features:**
- ✅ Full REST API
- ✅ PostgreSQL database
- ✅ Redis for background tasks
- ✅ MinIO (S3-compatible storage)
- ✅ File uploads & processing
- ✅ Background video processing
- ✅ Celery workers
- ✅ Task monitoring with Flower

**Access Points:**
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- MinIO Console: http://localhost:9001 (admin/admin123)
- Flower (Task Monitor): http://localhost:5555

### **Option 3: Manual Setup**
🔧 **For development with external services**

1. **Start PostgreSQL:**
```bash
# Using Homebrew:
brew install postgresql
brew services start postgresql
createdb video_ingest

# Or using Docker:
docker run -d --name postgres \
  -e POSTGRES_DB=video_ingest \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 postgres:15
```

2. **Start Redis:**
```bash
# Using Homebrew:
brew install redis
brew services start redis

# Or using Docker:
docker run -d --name redis -p 6379:6379 redis:7-alpine
```

3. **Set Environment Variables:**
```bash
export DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/video_ingest"
export REDIS_URL="redis://localhost:6379/0"
export SECRET_KEY="your-secret-key"
```

4. **Run the API:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

5. **Start Background Workers (Optional):**
```bash
# In separate terminals:
python scripts/start_celery_worker.py
python scripts/start_celery_beat.py
celery -A app.core.celery_app flower  # Monitoring
```

## 🧪 **Testing the API**

### **1. Health Check**
```bash
curl http://localhost:8000/api/v1/health/database
```

### **2. Create a User**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "TestPassword123",
    "full_name": "Test User"
  }'
```

### **3. Login**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "TestPassword123"
  }'
```

### **4. Use the Interactive Docs**
Visit http://localhost:8000/docs for a full interactive API explorer!

## 📊 **API Features Available**

### **Authentication & Users**
- ✅ User registration and login
- ✅ JWT token authentication
- ✅ User profile management
- ✅ Role-based access control

### **Video Management**
- ✅ Video metadata CRUD operations
- ✅ Video listing with pagination
- ✅ Search and filtering
- ✅ Public/private video visibility

### **File Uploads** (Docker/Manual setup only)
- ✅ Chunked file uploads
- ✅ S3-compatible storage
- ✅ Upload session management
- ✅ Progress tracking

### **Background Processing** (Docker/Manual setup only)
- ✅ Video transcoding
- ✅ Thumbnail generation
- ✅ Email notifications
- ✅ Webhook notifications
- ✅ Automated cleanup

### **Admin Features**
- ✅ User management
- ✅ System health monitoring
- ✅ Task monitoring (with background processing)
- ✅ Analytics and metrics

## 🛠️ **Development Tools**

### **Database Management**
```bash
# View SQLite database (Simple mode):
sqlite3 video_ingest.db ".tables"
sqlite3 video_ingest.db "SELECT * FROM users;"

# PostgreSQL (Docker/Manual):
psql -h localhost -U postgres -d video_ingest
```

### **API Testing**
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### **Logs**
```bash
# Simple mode: Check terminal output
# Docker mode: 
docker-compose -f docker-compose.dev.yml logs -f api
```

## 🔧 **Configuration**

### **Environment Variables**
```bash
# Database
DATABASE_URL=sqlite+aiosqlite:///./video_ingest.db  # Simple mode
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db  # Full mode

# Security
SECRET_KEY=your-secret-key-here

# Background Processing
REDIS_URL=redis://localhost:6379/0

# AWS S3 (for file uploads)
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
S3_BUCKET_NAME=your-bucket

# Notifications
SMTP_ENABLED=true
SMTP_HOST=smtp.gmail.com
WEBHOOK_URL=https://your-app.com/webhooks
```

## 🚨 **Troubleshooting**

### **Common Issues**

1. **Port already in use:**
```bash
# Kill process on port 8000:
lsof -ti:8000 | xargs kill -9
```

2. **Database connection failed:**
```bash
# Check if PostgreSQL is running:
brew services list | grep postgresql
# Or restart:
brew services restart postgresql
```

3. **Redis connection failed:**
```bash
# Check if Redis is running:
redis-cli ping
# Should return "PONG"
```

4. **Permission denied:**
```bash
# Make scripts executable:
chmod +x scripts/*.py
```

### **Reset Everything**
```bash
# Simple mode:
rm video_ingest.db

# Docker mode:
docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.dev.yml up
```

## 📚 **Next Steps**

1. **Explore the API** at http://localhost:8000/docs
2. **Create test users** and videos
3. **Try file uploads** (Docker mode)
4. **Monitor background tasks** at http://localhost:5555 (Docker mode)
5. **Check the logs** for any issues
6. **Read the full documentation** in the `docs/` folder

## 🎉 **You're Ready!**

The API is now running and ready for development. Visit the interactive documentation to explore all available endpoints and features!
