"""Unit tests for background processing system."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from app.core.celery_app import celery_app, TaskPriority
from app.services.s3 import S3Service
from app.services.video_processor import VideoProcessor
from app.services.task_monitor import TaskMonitor


@pytest.mark.unit
def test_celery_app_configuration():
    """Test Celery app configuration."""
    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.accept_content == ["json"]
    assert celery_app.conf.result_serializer == "json"
    assert celery_app.conf.timezone == "UTC"
    assert celery_app.conf.enable_utc is True


@pytest.mark.unit
def test_task_priority_constants():
    """Test task priority constants."""
    assert TaskPriority.CRITICAL == 9
    assert TaskPriority.HIGH == 7
    assert TaskPriority.NORMAL == 5
    assert TaskPriority.LOW == 3
    assert TaskPriority.BACKGROUND == 1


@pytest.mark.unit
def test_celery_task_routes():
    """Test Celery task routing configuration."""
    routes = celery_app.conf.task_routes
    
    assert "app.tasks.video_processing.*" in routes
    assert "app.tasks.file_upload.*" in routes
    assert "app.tasks.notifications.*" in routes
    assert "app.tasks.cleanup.*" in routes
    
    assert routes["app.tasks.video_processing.*"]["queue"] == "video_processing"
    assert routes["app.tasks.file_upload.*"]["queue"] == "file_upload"
    assert routes["app.tasks.notifications.*"]["queue"] == "notifications"
    assert routes["app.tasks.cleanup.*"]["queue"] == "cleanup"


@pytest.mark.unit
def test_celery_beat_schedule():
    """Test Celery beat schedule configuration."""
    schedule = celery_app.conf.beat_schedule
    
    assert "cleanup-expired-sessions" in schedule
    assert "cleanup-failed-uploads" in schedule
    assert "generate-analytics" in schedule
    
    # Check task names
    assert schedule["cleanup-expired-sessions"]["task"] == "app.tasks.cleanup.cleanup_expired_upload_sessions"
    assert schedule["cleanup-failed-uploads"]["task"] == "app.tasks.cleanup.cleanup_failed_uploads"
    assert schedule["generate-analytics"]["task"] == "app.tasks.cleanup.generate_daily_analytics"


@pytest.mark.unit
@patch('boto3.client')
@patch('boto3.resource')
def test_s3_service_initialization(mock_resource, mock_client):
    """Test S3 service initialization."""
    mock_client.return_value = Mock()
    mock_resource.return_value = Mock()
    
    s3_service = S3Service()
    
    assert s3_service.bucket_name == "video-storage-bucket"
    assert s3_service.region == "us-east-1"
    assert s3_service.s3_client is not None
    assert s3_service.s3_resource is not None


@pytest.mark.unit
@patch('boto3.client')
def test_s3_create_presigned_url(mock_client):
    """Test S3 presigned URL creation."""
    mock_s3_client = Mock()
    mock_s3_client.generate_presigned_url.return_value = "https://example.com/presigned-url"
    mock_client.return_value = mock_s3_client
    
    s3_service = S3Service()
    url = s3_service.create_presigned_url("test-key")
    
    assert url == "https://example.com/presigned-url"
    mock_s3_client.generate_presigned_url.assert_called_once()


@pytest.mark.unit
@patch('boto3.client')
def test_s3_create_multipart_upload(mock_client):
    """Test S3 multipart upload creation."""
    mock_s3_client = Mock()
    mock_s3_client.create_multipart_upload.return_value = {"UploadId": "test-upload-id"}
    mock_client.return_value = mock_s3_client
    
    s3_service = S3Service()
    upload_id = s3_service.create_multipart_upload("test-key", "video/mp4")
    
    assert upload_id == "test-upload-id"
    mock_s3_client.create_multipart_upload.assert_called_once()


@pytest.mark.unit
@patch('subprocess.run')
def test_video_processor_check_ffmpeg(mock_run):
    """Test FFmpeg availability check."""
    mock_run.return_value = Mock()
    
    # Reset mock to avoid counting initialization call
    mock_run.reset_mock()

    processor = VideoProcessor()
    result = processor._check_ffmpeg()

    assert result is True
    mock_run.assert_called_once()


@pytest.mark.unit
@patch('subprocess.run')
def test_video_processor_extract_metadata(mock_run):
    """Test video metadata extraction."""
    mock_metadata = {
        "streams": [
            {
                "codec_type": "video",
                "width": 1920,
                "height": 1080,
                "codec_name": "h264",
                "r_frame_rate": "30/1",
                "pix_fmt": "yuv420p"
            },
            {
                "codec_type": "audio",
                "codec_name": "aac",
                "channels": 2,
                "sample_rate": "44100"
            }
        ],
        "format": {
            "duration": "120.5",
            "size": "10485760",
            "bit_rate": "1000000",
            "format_name": "mp4"
        }
    }
    
    mock_run.return_value = Mock(stdout=str(mock_metadata).replace("'", '"'))
    
    processor = VideoProcessor()
    
    with patch('json.loads', return_value=mock_metadata):
        metadata = processor.extract_metadata("test-video.mp4")
    
    assert metadata is not None
    assert metadata["width"] == 1920
    assert metadata["height"] == 1080
    assert metadata["duration"] == 120.5
    assert metadata["codec"] == "h264"


@pytest.mark.unit
def test_video_processor_parse_frame_rate():
    """Test frame rate parsing."""
    processor = VideoProcessor()
    
    assert processor._parse_frame_rate("30/1") == 30.0
    assert processor._parse_frame_rate("25/1") == 25.0
    assert processor._parse_frame_rate("0/0") == 0.0
    assert processor._parse_frame_rate(None) == 0.0
    assert processor._parse_frame_rate("invalid") == 0.0


@pytest.mark.unit
def test_video_processor_format_duration():
    """Test duration formatting."""
    processor = VideoProcessor()
    
    assert processor._format_duration(65) == "01:05"
    assert processor._format_duration(3665) == "01:01:05"
    assert processor._format_duration(30) == "00:30"


@pytest.mark.unit
@patch('subprocess.run')
def test_video_processor_generate_thumbnail(mock_run):
    """Test thumbnail generation."""
    mock_run.return_value = Mock()
    
    # Reset mock to avoid counting initialization call
    mock_run.reset_mock()

    processor = VideoProcessor()

    with patch('os.path.exists', return_value=True):
        result = processor.generate_thumbnail(
            "input.mp4",
            "output.jpg",
            timestamp="00:00:05"
        )

    assert result is True
    mock_run.assert_called_once()


@pytest.mark.unit
@patch('subprocess.run')
def test_video_processor_transcode_video(mock_run):
    """Test video transcoding."""
    mock_run.return_value = Mock()
    
    # Reset mock to avoid counting initialization call
    mock_run.reset_mock()

    processor = VideoProcessor()

    with patch('os.path.exists', return_value=True):
        result = processor.transcode_video(
            "input.mp4",
            "output.mp4",
            quality="720p"
        )

    assert result is True
    mock_run.assert_called_once()


@pytest.mark.unit
def test_task_monitor_initialization():
    """Test task monitor initialization."""
    monitor = TaskMonitor()
    assert monitor.celery_app is not None


@pytest.mark.unit
@patch('celery.result.AsyncResult')
@patch('app.services.task_monitor.celery_app')
def test_task_monitor_get_task_status(mock_celery_app, mock_result):
    """Test getting task status."""
    mock_task_result = Mock()
    mock_task_result.status = "SUCCESS"
    mock_task_result.result = {"message": "Task completed"}
    mock_task_result.ready.return_value = True
    mock_task_result.failed.return_value = False
    mock_task_result.date_done = None
    mock_task_result.traceback = None

    mock_result.return_value = mock_task_result

    monitor = TaskMonitor()
    monitor.celery_app = mock_celery_app  # Use mock instead of real celery app
    status = monitor.get_task_status("test-task-id")

    assert status["task_id"] == "test-task-id"
    assert status["status"] == "SUCCESS"
    assert status["result"] == {"message": "Task completed"}


@pytest.mark.unit
def test_task_monitor_cancel_task():
    """Test task cancellation."""
    monitor = TaskMonitor()
    
    with patch.object(monitor.celery_app.control, 'revoke') as mock_revoke:
        result = monitor.cancel_task("test-task-id")
        
        assert result is True
        mock_revoke.assert_called_once_with("test-task-id", terminate=False)


@pytest.mark.unit
def test_task_monitor_get_worker_stats():
    """Test getting worker statistics."""
    monitor = TaskMonitor()
    
    mock_stats = {
        "worker1@hostname": {
            "pool": {"max-concurrency": 4},
            "total": {"tasks.received": 100}
        }
    }
    
    mock_inspect = Mock()
    mock_inspect.stats.return_value = mock_stats
    mock_inspect.active.return_value = {"worker1@hostname": []}
    mock_inspect.reserved.return_value = {"worker1@hostname": []}
    mock_inspect.scheduled.return_value = {"worker1@hostname": []}
    
    with patch.object(monitor.celery_app.control, 'inspect', return_value=mock_inspect):
        stats = monitor.get_worker_stats()
        
        assert "workers" in stats
        assert "total_workers" in stats
        assert stats["total_workers"] == 1


@pytest.mark.unit
def test_task_monitor_health_check():
    """Test task system health check."""
    monitor = TaskMonitor()
    
    mock_inspect = Mock()
    mock_inspect.ping.return_value = {"worker1@hostname": "pong"}
    mock_inspect.stats.return_value = {"worker1@hostname": {}}
    
    with patch.object(monitor.celery_app.control, 'inspect', return_value=mock_inspect):
        health = monitor.health_check()
        
        assert health["status"] == "healthy"
        assert "broker_status" in health
        assert "workers" in health
        assert "timestamp" in health


@pytest.mark.unit
def test_task_monitor_health_check_no_workers():
    """Test health check when no workers are available."""
    monitor = TaskMonitor()
    
    mock_inspect = Mock()
    mock_inspect.ping.return_value = None
    
    with patch.object(monitor.celery_app.control, 'inspect', return_value=mock_inspect):
        health = monitor.health_check()
        
        assert health["status"] == "unhealthy"
        assert health["error"] == "No workers responding"
