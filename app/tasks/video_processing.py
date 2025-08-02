"""Video processing background tasks."""

from __future__ import annotations

import logging
import os
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from celery import current_task
from app.core.celery_app import video_task
from app.models.processing_job import ProcessingJob, JobStatus, JobType
from app.models.video import Video, VideoStatus
from app.services.s3 import s3_service
from app.services.video_processor import video_processor
from app.tasks.notifications import send_processing_notification

logger = logging.getLogger(__name__)


@video_task
def process_uploaded_video(self, video_id: str) -> dict[str, Any]:
    """Process a newly uploaded video."""
    logger.info(f"Starting video processing for video {video_id}")
    
    try:
        # Update task progress
        self.update_state(
            state="PROGRESS",
            meta={"current": 0, "total": 100, "status": "Starting video processing"}
        )
        
        # Get video from database
        video = _get_video_sync(video_id)
        if not video:
            raise ValueError(f"Video {video_id} not found")
        
        # Create processing job
        job_id = _create_processing_job_sync(
            video_id=video_id,
            job_type=JobType.TRANSCODING,
            task_id=self.request.id,
        )
        
        # Download video from S3
        self.update_state(
            state="PROGRESS",
            meta={"current": 10, "total": 100, "status": "Downloading video from S3"}
        )
        
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, f"input_{video_id}.mp4")
            
            if not s3_service.download_file(video.s3_key, input_path):
                raise Exception("Failed to download video from S3")
            
            # Validate video file
            self.update_state(
                state="PROGRESS",
                meta={"current": 20, "total": 100, "status": "Validating video file"}
            )
            
            is_valid, error_msg = video_processor.validate_video_file(input_path)
            if not is_valid:
                raise Exception(f"Invalid video file: {error_msg}")
            
            # Extract metadata
            self.update_state(
                state="PROGRESS",
                meta={"current": 30, "total": 100, "status": "Extracting video metadata"}
            )
            
            metadata = video_processor.get_video_info(input_path)
            if not metadata:
                raise Exception("Failed to extract video metadata")
            
            # Update video with metadata
            _update_video_metadata_sync(video_id, metadata)
            
            # Generate thumbnail
            self.update_state(
                state="PROGRESS",
                meta={"current": 50, "total": 100, "status": "Generating thumbnail"}
            )
            
            thumbnail_path = os.path.join(temp_dir, f"thumb_{video_id}.jpg")
            if video_processor.generate_thumbnail(input_path, thumbnail_path):
                # Upload thumbnail to S3
                thumbnail_key = f"thumbnails/{video_id}/thumbnail.jpg"
                with open(thumbnail_path, "rb") as thumb_file:
                    if s3_service.upload_file(thumb_file, thumbnail_key, "image/jpeg"):
                        _update_video_thumbnail_sync(video_id, thumbnail_key)
            
            # Transcode video (optional - for different qualities)
            self.update_state(
                state="PROGRESS",
                meta={"current": 70, "total": 100, "status": "Transcoding video"}
            )
            
            # For now, just optimize the original video
            optimized_path = os.path.join(temp_dir, f"optimized_{video_id}.mp4")
            
            def progress_callback(time_str: str):
                # Update progress based on transcoding
                pass
            
            if video_processor.transcode_video(
                input_path, 
                optimized_path, 
                progress_callback=progress_callback
            ):
                # Upload optimized video
                optimized_key = f"videos/{video_id}/optimized.mp4"
                with open(optimized_path, "rb") as opt_file:
                    if s3_service.upload_file(opt_file, optimized_key, "video/mp4"):
                        # Update video with optimized version
                        pass
            
            # Mark video as processed
            self.update_state(
                state="PROGRESS",
                meta={"current": 90, "total": 100, "status": "Finalizing processing"}
            )
            
            _update_video_status_sync(video_id, VideoStatus.PROCESSED)
            _complete_processing_job_sync(job_id, {"metadata": metadata})
            
            # Send notification
            send_processing_notification.delay(
                video_id=video_id,
                status="completed",
                message="Video processing completed successfully"
            )
            
            self.update_state(
                state="SUCCESS",
                meta={"current": 100, "total": 100, "status": "Processing completed"}
            )
            
            return {
                "video_id": video_id,
                "status": "completed",
                "metadata": metadata,
            }
    
    except Exception as e:
        logger.error(f"Error processing video {video_id}: {e}")
        
        # Mark video as failed
        _update_video_status_sync(video_id, VideoStatus.FAILED)
        if 'job_id' in locals():
            _fail_processing_job_sync(job_id, str(e))
        
        # Send failure notification
        send_processing_notification.delay(
            video_id=video_id,
            status="failed",
            message=f"Video processing failed: {str(e)}"
        )
        
        raise


@video_task
def generate_video_thumbnail(self, video_id: str, timestamp: str = "00:00:01") -> dict[str, Any]:
    """Generate thumbnail for a video at specific timestamp."""
    logger.info(f"Generating thumbnail for video {video_id} at {timestamp}")
    
    try:
        video = _get_video_sync(video_id)
        if not video:
            raise ValueError(f"Video {video_id} not found")
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Download video
            input_path = os.path.join(temp_dir, f"video_{video_id}.mp4")
            if not s3_service.download_file(video.s3_key, input_path):
                raise Exception("Failed to download video from S3")
            
            # Generate thumbnail
            thumbnail_path = os.path.join(temp_dir, f"thumb_{video_id}_{timestamp.replace(':', '')}.jpg")
            if not video_processor.generate_thumbnail(input_path, thumbnail_path, timestamp):
                raise Exception("Failed to generate thumbnail")
            
            # Upload to S3
            thumbnail_key = f"thumbnails/{video_id}/thumb_{timestamp.replace(':', '')}.jpg"
            with open(thumbnail_path, "rb") as thumb_file:
                if not s3_service.upload_file(thumb_file, thumbnail_key, "image/jpeg"):
                    raise Exception("Failed to upload thumbnail to S3")
            
            return {
                "video_id": video_id,
                "thumbnail_key": thumbnail_key,
                "timestamp": timestamp,
            }
    
    except Exception as e:
        logger.error(f"Error generating thumbnail for video {video_id}: {e}")
        raise


@video_task
def transcode_video_quality(self, video_id: str, quality: str = "720p") -> dict[str, Any]:
    """Transcode video to specific quality."""
    logger.info(f"Transcoding video {video_id} to {quality}")
    
    try:
        video = _get_video_sync(video_id)
        if not video:
            raise ValueError(f"Video {video_id} not found")
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Download original video
            input_path = os.path.join(temp_dir, f"original_{video_id}.mp4")
            if not s3_service.download_file(video.s3_key, input_path):
                raise Exception("Failed to download video from S3")
            
            # Transcode
            output_path = os.path.join(temp_dir, f"transcoded_{video_id}_{quality}.mp4")
            if not video_processor.transcode_video(input_path, output_path, quality=quality):
                raise Exception(f"Failed to transcode video to {quality}")
            
            # Upload transcoded version
            transcoded_key = f"videos/{video_id}/transcoded_{quality}.mp4"
            with open(output_path, "rb") as transcoded_file:
                if not s3_service.upload_file(transcoded_file, transcoded_key, "video/mp4"):
                    raise Exception("Failed to upload transcoded video to S3")
            
            return {
                "video_id": video_id,
                "quality": quality,
                "transcoded_key": transcoded_key,
            }
    
    except Exception as e:
        logger.error(f"Error transcoding video {video_id} to {quality}: {e}")
        raise


# Synchronous database helper functions
def _get_video_sync(video_id: str) -> Optional[Video]:
    """Get video synchronously."""
    # This would need to be implemented with sync database session
    # For now, return None - this needs proper sync DB implementation
    return None


def _create_processing_job_sync(video_id: str, job_type: ProcessingJobType, task_id: str) -> str:
    """Create processing job synchronously."""
    # Implementation needed
    return str(uuid.uuid4())


def _update_video_metadata_sync(video_id: str, metadata: dict[str, Any]) -> None:
    """Update video metadata synchronously."""
    # Implementation needed
    pass


def _update_video_thumbnail_sync(video_id: str, thumbnail_key: str) -> None:
    """Update video thumbnail synchronously."""
    # Implementation needed
    pass


def _update_video_status_sync(video_id: str, status: VideoStatus) -> None:
    """Update video status synchronously."""
    # Implementation needed
    pass


def _complete_processing_job_sync(job_id: str, result: dict[str, Any]) -> None:
    """Complete processing job synchronously."""
    # Implementation needed
    pass


def _fail_processing_job_sync(job_id: str, error_message: str) -> None:
    """Fail processing job synchronously."""
    # Implementation needed
    pass
