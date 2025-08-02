"""Cleanup and maintenance background tasks."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from app.core.celery_app import cleanup_task
from app.models.upload_session import UploadStatus
from app.models.video import VideoStatus
from app.services.s3 import s3_service

logger = logging.getLogger(__name__)


@cleanup_task
def cleanup_expired_upload_sessions(self) -> dict[str, Any]:
    """Clean up expired upload sessions."""
    logger.info("Starting cleanup of expired upload sessions")
    
    try:
        # Get expired sessions
        expired_sessions = _get_expired_upload_sessions_sync()
        
        cleaned_count = 0
        failed_count = 0
        
        for session in expired_sessions:
            try:
                # Abort multipart upload in S3
                if session.s3_upload_id:
                    s3_service.abort_multipart_upload(
                        session.s3_key,
                        session.s3_upload_id,
                    )
                
                # Delete any partial files
                if s3_service.file_exists(session.s3_key):
                    s3_service.delete_file(session.s3_key)
                
                # Update session status
                _update_upload_session_status_sync(session.id, UploadStatus.EXPIRED)
                
                # Update associated video status
                if session.video_id:
                    _update_video_status_sync(session.video_id, VideoStatus.FAILED)
                
                cleaned_count += 1
                
            except Exception as e:
                logger.error(f"Error cleaning up session {session.id}: {e}")
                failed_count += 1
        
        logger.info(f"Cleaned up {cleaned_count} expired sessions, {failed_count} failed")
        
        return {
            "cleaned_count": cleaned_count,
            "failed_count": failed_count,
            "total_expired": len(expired_sessions),
        }
    
    except Exception as e:
        logger.error(f"Error in cleanup_expired_upload_sessions: {e}")
        raise


@cleanup_task
def cleanup_failed_uploads(self) -> dict[str, Any]:
    """Clean up failed upload files from S3."""
    logger.info("Starting cleanup of failed uploads")
    
    try:
        # Get failed uploads older than 24 hours
        cutoff_time = datetime.utcnow() - timedelta(hours=24)
        failed_uploads = _get_failed_uploads_sync(cutoff_time)
        
        cleaned_count = 0
        failed_count = 0
        
        for upload in failed_uploads:
            try:
                # Delete file from S3
                if s3_service.file_exists(upload.s3_key):
                    s3_service.delete_file(upload.s3_key)
                
                # Delete thumbnail if exists
                thumbnail_key = f"thumbnails/{upload.video_id}/thumbnail.jpg"
                if s3_service.file_exists(thumbnail_key):
                    s3_service.delete_file(thumbnail_key)
                
                cleaned_count += 1
                
            except Exception as e:
                logger.error(f"Error cleaning up failed upload {upload.id}: {e}")
                failed_count += 1
        
        logger.info(f"Cleaned up {cleaned_count} failed uploads, {failed_count} failed")
        
        return {
            "cleaned_count": cleaned_count,
            "failed_count": failed_count,
            "total_failed": len(failed_uploads),
        }
    
    except Exception as e:
        logger.error(f"Error in cleanup_failed_uploads: {e}")
        raise


@cleanup_task
def cleanup_orphaned_files(self) -> dict[str, Any]:
    """Clean up orphaned files in S3 that don't have database records."""
    logger.info("Starting cleanup of orphaned files")
    
    try:
        # List all files in S3
        s3_files = s3_service.list_files(prefix="videos/", max_keys=10000)
        
        # Get all video S3 keys from database
        db_keys = _get_all_video_s3_keys_sync()
        db_keys_set = set(db_keys)
        
        orphaned_count = 0
        failed_count = 0
        
        for file_info in s3_files:
            s3_key = file_info["key"]
            
            # Skip if file is in database
            if s3_key in db_keys_set:
                continue
            
            # Skip recent files (less than 1 hour old)
            if file_info["last_modified"] > datetime.utcnow() - timedelta(hours=1):
                continue
            
            try:
                # Delete orphaned file
                s3_service.delete_file(s3_key)
                orphaned_count += 1
                logger.info(f"Deleted orphaned file: {s3_key}")
                
            except Exception as e:
                logger.error(f"Error deleting orphaned file {s3_key}: {e}")
                failed_count += 1
        
        logger.info(f"Cleaned up {orphaned_count} orphaned files, {failed_count} failed")
        
        return {
            "orphaned_count": orphaned_count,
            "failed_count": failed_count,
            "total_s3_files": len(s3_files),
            "total_db_keys": len(db_keys),
        }
    
    except Exception as e:
        logger.error(f"Error in cleanup_orphaned_files: {e}")
        raise


@cleanup_task
def cleanup_old_processing_jobs(self) -> dict[str, Any]:
    """Clean up old processing job records."""
    logger.info("Starting cleanup of old processing jobs")
    
    try:
        # Delete processing jobs older than 30 days
        cutoff_time = datetime.utcnow() - timedelta(days=30)
        deleted_count = _delete_old_processing_jobs_sync(cutoff_time)
        
        logger.info(f"Deleted {deleted_count} old processing jobs")
        
        return {
            "deleted_count": deleted_count,
            "cutoff_time": cutoff_time.isoformat(),
        }
    
    except Exception as e:
        logger.error(f"Error in cleanup_old_processing_jobs: {e}")
        raise


@cleanup_task
def generate_daily_analytics(self) -> dict[str, Any]:
    """Generate daily analytics and cleanup old data."""
    logger.info("Generating daily analytics")
    
    try:
        today = datetime.utcnow().date()
        
        # Generate analytics
        analytics = {
            "date": today.isoformat(),
            "total_videos": _count_videos_sync(),
            "total_users": _count_users_sync(),
            "videos_uploaded_today": _count_videos_uploaded_today_sync(today),
            "videos_processed_today": _count_videos_processed_today_sync(today),
            "total_storage_gb": _calculate_total_storage_sync(),
            "active_upload_sessions": _count_active_upload_sessions_sync(),
            "failed_uploads_today": _count_failed_uploads_today_sync(today),
        }
        
        # Store analytics
        _store_daily_analytics_sync(analytics)
        
        # Cleanup old analytics (keep 90 days)
        cutoff_date = today - timedelta(days=90)
        _cleanup_old_analytics_sync(cutoff_date)
        
        logger.info(f"Generated analytics for {today}")
        
        return analytics
    
    except Exception as e:
        logger.error(f"Error generating daily analytics: {e}")
        raise


@cleanup_task
def optimize_database(self) -> dict[str, Any]:
    """Perform database optimization tasks."""
    logger.info("Starting database optimization")
    
    try:
        # Update video statistics
        updated_videos = _update_video_statistics_sync()
        
        # Update user statistics
        updated_users = _update_user_statistics_sync()
        
        # Cleanup old logs
        deleted_logs = _cleanup_old_logs_sync()
        
        logger.info("Database optimization completed")
        
        return {
            "updated_videos": updated_videos,
            "updated_users": updated_users,
            "deleted_logs": deleted_logs,
        }
    
    except Exception as e:
        logger.error(f"Error in database optimization: {e}")
        raise


@cleanup_task
def health_check_services(self) -> dict[str, Any]:
    """Perform health checks on external services."""
    logger.info("Performing service health checks")
    
    try:
        results = {}
        
        # Check S3 connectivity
        try:
            s3_service.list_files(max_keys=1)
            results["s3"] = "healthy"
        except Exception as e:
            results["s3"] = f"unhealthy: {str(e)}"
        
        # Check database connectivity
        try:
            _test_database_connection_sync()
            results["database"] = "healthy"
        except Exception as e:
            results["database"] = f"unhealthy: {str(e)}"
        
        # Check Redis connectivity (Celery broker)
        try:
            from app.core.celery_app import celery_app
            celery_app.control.ping(timeout=5)
            results["redis"] = "healthy"
        except Exception as e:
            results["redis"] = f"unhealthy: {str(e)}"
        
        logger.info(f"Health check results: {results}")
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "services": results,
            "overall_status": "healthy" if all("healthy" in status for status in results.values()) else "degraded",
        }
    
    except Exception as e:
        logger.error(f"Error in service health checks: {e}")
        raise


# Synchronous database helper functions (need implementation)
def _get_expired_upload_sessions_sync():
    """Get expired upload sessions."""
    # Implementation needed
    return []


def _get_failed_uploads_sync(cutoff_time: datetime):
    """Get failed uploads older than cutoff time."""
    # Implementation needed
    return []


def _get_all_video_s3_keys_sync():
    """Get all video S3 keys from database."""
    # Implementation needed
    return []


def _update_upload_session_status_sync(session_id: str, status: UploadStatus) -> None:
    """Update upload session status."""
    # Implementation needed
    pass


def _update_video_status_sync(video_id: str, status: VideoStatus) -> None:
    """Update video status."""
    # Implementation needed
    pass


def _delete_old_processing_jobs_sync(cutoff_time: datetime) -> int:
    """Delete old processing jobs."""
    # Implementation needed
    return 0


def _count_videos_sync() -> int:
    """Count total videos."""
    # Implementation needed
    return 0


def _count_users_sync() -> int:
    """Count total users."""
    # Implementation needed
    return 0


def _count_videos_uploaded_today_sync(date) -> int:
    """Count videos uploaded today."""
    # Implementation needed
    return 0


def _count_videos_processed_today_sync(date) -> int:
    """Count videos processed today."""
    # Implementation needed
    return 0


def _calculate_total_storage_sync() -> float:
    """Calculate total storage in GB."""
    # Implementation needed
    return 0.0


def _count_active_upload_sessions_sync() -> int:
    """Count active upload sessions."""
    # Implementation needed
    return 0


def _count_failed_uploads_today_sync(date) -> int:
    """Count failed uploads today."""
    # Implementation needed
    return 0


def _store_daily_analytics_sync(analytics: dict[str, Any]) -> None:
    """Store daily analytics."""
    # Implementation needed
    pass


def _cleanup_old_analytics_sync(cutoff_date) -> None:
    """Cleanup old analytics."""
    # Implementation needed
    pass


def _update_video_statistics_sync() -> int:
    """Update video statistics."""
    # Implementation needed
    return 0


def _update_user_statistics_sync() -> int:
    """Update user statistics."""
    # Implementation needed
    return 0


def _cleanup_old_logs_sync() -> int:
    """Cleanup old logs."""
    # Implementation needed
    return 0


def _test_database_connection_sync() -> None:
    """Test database connection."""
    # Implementation needed
    pass
