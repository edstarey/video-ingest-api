# Background Processing System

This document describes the background processing system for the Video Ingest API, built with Celery and Redis.

## Overview

The background processing system handles:
- Video file processing and transcoding
- File upload management
- Notification delivery
- System cleanup and maintenance
- Analytics generation

## Architecture

### Components

1. **Celery Workers** - Process background tasks
2. **Redis** - Message broker and result backend
3. **Task Queues** - Organized by task type
4. **Periodic Tasks** - Scheduled maintenance tasks
5. **Monitoring** - Task status and system health

### Task Queues

- `video_processing` - Video transcoding, thumbnail generation
- `file_upload` - File upload handling and validation
- `notifications` - Email and webhook notifications
- `cleanup` - System maintenance and cleanup

## Task Types

### Video Processing Tasks

#### `process_uploaded_video`
Processes a newly uploaded video file:
1. Downloads video from S3
2. Validates video file
3. Extracts metadata (duration, resolution, codec)
4. Generates thumbnail
5. Transcodes video (optional)
6. Updates database with results
7. Sends completion notification

```python
from app.tasks.video_processing import process_uploaded_video

# Trigger video processing
task = process_uploaded_video.delay(video_id="123")
```

#### `generate_video_thumbnail`
Generates thumbnail at specific timestamp:
```python
from app.tasks.video_processing import generate_video_thumbnail

task = generate_video_thumbnail.delay(
    video_id="123",
    timestamp="00:01:30"
)
```

#### `transcode_video_quality`
Transcodes video to specific quality:
```python
from app.tasks.video_processing import transcode_video_quality

task = transcode_video_quality.delay(
    video_id="123",
    quality="720p"
)
```

### File Upload Tasks

#### `finalize_multipart_upload`
Completes S3 multipart upload:
```python
from app.tasks.file_upload import finalize_multipart_upload

task = finalize_multipart_upload.delay(
    upload_session_id="session-123",
    video_id="video-123",
    parts=[{"PartNumber": 1, "ETag": "etag1"}]
)
```

#### `validate_uploaded_file`
Validates uploaded file integrity:
```python
from app.tasks.file_upload import validate_uploaded_file

task = validate_uploaded_file.delay(
    video_id="123",
    expected_hash="abc123def456"
)
```

### Notification Tasks

#### `send_processing_notification`
Sends processing status notification:
```python
from app.tasks.notifications import send_processing_notification

task = send_processing_notification.delay(
    video_id="123",
    status="completed",
    message="Video processing completed successfully"
)
```

#### `send_email_notification`
Sends email notification:
```python
from app.tasks.notifications import send_email_notification

task = send_email_notification.delay(
    to_email="user@example.com",
    subject="Video Ready",
    template="video_ready",
    context={"video_title": "My Video"}
)
```

### Cleanup Tasks

#### `cleanup_expired_upload_sessions`
Cleans up expired upload sessions (runs every 5 minutes):
- Aborts incomplete multipart uploads
- Deletes partial files from S3
- Updates database status

#### `cleanup_failed_uploads`
Cleans up failed uploads (runs hourly):
- Removes failed upload files from S3
- Cleans up associated thumbnails

#### `generate_daily_analytics`
Generates daily analytics (runs daily):
- Counts videos uploaded/processed
- Calculates storage usage
- Stores analytics data

## Configuration

### Environment Variables

```bash
# Redis/Celery
REDIS_URL=redis://localhost:6379/0

# AWS S3
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=video-ingest-bucket

# Video Processing
FFMPEG_PATH=/usr/bin/ffmpeg
FFPROBE_PATH=/usr/bin/ffprobe
MAX_VIDEO_SIZE_MB=1000

# Notifications
SMTP_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
WEBHOOK_URL=https://your-app.com/webhooks/video-events
```

### Celery Configuration

Key settings in `app/core/celery_app.py`:

```python
celery_app.conf.update(
    task_serializer="json",
    result_expires=3600,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=1000,
)
```

## Running the System

### Development with Docker Compose

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up

# Start specific services
docker-compose -f docker-compose.dev.yml up postgres redis minio
docker-compose -f docker-compose.dev.yml up api celery-worker
```

### Manual Setup

1. **Start Redis**:
```bash
redis-server
```

2. **Start Celery Worker**:
```bash
python scripts/start_celery_worker.py
```

3. **Start Celery Beat** (for periodic tasks):
```bash
python scripts/start_celery_beat.py
```

4. **Start Flower** (monitoring):
```bash
celery -A app.core.celery_app flower
```

## Monitoring

### Task Status API

Get task status:
```bash
GET /api/v1/tasks/status/{task_id}
```

Cancel task:
```bash
POST /api/v1/tasks/cancel/{task_id}
```

Get worker stats:
```bash
GET /api/v1/tasks/workers
```

Get queue stats:
```bash
GET /api/v1/tasks/queues
```

### Flower Dashboard

Access Flower at `http://localhost:5555` for:
- Real-time task monitoring
- Worker status and statistics
- Task history and results
- Queue management

### Health Checks

System health check:
```bash
GET /api/v1/tasks/health
```

Returns:
```json
{
  "status": "healthy",
  "broker_status": "healthy",
  "workers": {
    "total_workers": 2,
    "online_workers": 2
  },
  "queues": {
    "video_processing": {"active": 1, "reserved": 0},
    "file_upload": {"active": 0, "reserved": 2}
  }
}
```

## Error Handling

### Retry Logic

Tasks automatically retry on failure:
- Video processing: 3 retries with 60s delay
- File upload: 5 retries with 30s delay
- Notifications: 3 retries with 10s delay
- Cleanup: 2 retries with 300s delay

### Dead Letter Queue

Failed tasks after max retries are logged and can be:
- Manually retried via API
- Investigated through Flower
- Cleaned up by maintenance tasks

## Performance Tuning

### Worker Scaling

Scale workers based on load:
```bash
# Start multiple workers
celery -A app.core.celery_app worker --concurrency=8
celery -A app.core.celery_app worker --queues=video_processing --concurrency=4
celery -A app.core.celery_app worker --queues=notifications --concurrency=2
```

### Queue Priorities

Tasks have different priorities:
- Critical: 9 (system failures)
- High: 7 (user-facing operations)
- Normal: 5 (regular processing)
- Low: 3 (analytics)
- Background: 1 (cleanup)

### Resource Limits

Configure resource limits:
```python
# Time limits
--time-limit=3600        # 1 hour hard limit
--soft-time-limit=3300   # 55 minutes soft limit

# Memory limits
--max-memory-per-child=200000  # 200MB per child
```

## Troubleshooting

### Common Issues

1. **Workers not starting**:
   - Check Redis connectivity
   - Verify Python path and imports
   - Check log files for errors

2. **Tasks stuck in PENDING**:
   - Restart workers
   - Check queue routing
   - Verify task registration

3. **High memory usage**:
   - Reduce `max-tasks-per-child`
   - Monitor video file sizes
   - Check for memory leaks

4. **S3 upload failures**:
   - Verify AWS credentials
   - Check S3 bucket permissions
   - Monitor network connectivity

### Debugging

Enable debug logging:
```bash
export CELERY_WORKER_LOGLEVEL=DEBUG
python scripts/start_celery_worker.py
```

Monitor task execution:
```python
from app.services.task_monitor import task_monitor

# Get task status
status = task_monitor.get_task_status("task-id")
print(status)

# Get system metrics
metrics = task_monitor.get_system_metrics()
print(metrics)
```

## Security

### Task Authentication

Tasks verify user permissions before execution:
- Video processing checks video ownership
- File operations validate upload sessions
- Admin tasks require admin privileges

### Webhook Security

Webhooks include HMAC signatures:
```python
# Webhook payload includes signature
headers = {
    "X-Webhook-Signature": "sha256=abc123...",
    "Content-Type": "application/json"
}
```

### S3 Security

- Use IAM roles with minimal permissions
- Enable S3 bucket versioning
- Configure lifecycle policies for cleanup
