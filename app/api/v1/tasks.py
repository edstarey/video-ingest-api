"""Task monitoring and management endpoints."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_admin_user, get_current_active_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.services.task_monitor import task_monitor
from app.tasks.video_processing import process_uploaded_video
from app.tasks.cleanup import cleanup_expired_upload_sessions

router = APIRouter()


@router.get("/status/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: User = Depends(get_current_active_user),
) -> dict[str, Any]:
    """Get status of a specific task."""
    try:
        status_info = task_monitor.get_task_status(task_id)
        return status_info
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting task status: {str(e)}"
        )


@router.post("/cancel/{task_id}", response_model=MessageResponse)
async def cancel_task(
    task_id: str,
    terminate: bool = Query(False, description="Force terminate the task"),
    current_user: User = Depends(get_current_admin_user),
) -> MessageResponse:
    """Cancel a running task (admin only)."""
    try:
        success = task_monitor.cancel_task(task_id, terminate=terminate)
        
        if success:
            return MessageResponse(
                message=f"Task {task_id} cancelled successfully",
                success=True,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to cancel task"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error cancelling task: {str(e)}"
        )


@router.post("/retry/{task_id}", response_model=MessageResponse)
async def retry_failed_task(
    task_id: str,
    current_user: User = Depends(get_current_admin_user),
) -> MessageResponse:
    """Retry a failed task (admin only)."""
    try:
        success = task_monitor.retry_failed_task(task_id)
        
        if success:
            return MessageResponse(
                message=f"Task {task_id} retried successfully",
                success=True,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to retry task or task is not in failed state"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrying task: {str(e)}"
        )


@router.get("/workers")
async def get_worker_stats(
    current_user: User = Depends(get_current_admin_user),
) -> dict[str, Any]:
    """Get Celery worker statistics (admin only)."""
    try:
        return task_monitor.get_worker_stats()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting worker stats: {str(e)}"
        )


@router.get("/queues")
async def get_queue_stats(
    current_user: User = Depends(get_current_admin_user),
) -> dict[str, Any]:
    """Get task queue statistics (admin only)."""
    try:
        return task_monitor.get_queue_stats()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting queue stats: {str(e)}"
        )


@router.get("/health")
async def get_task_system_health(
    current_user: User = Depends(get_current_admin_user),
) -> dict[str, Any]:
    """Get task system health status (admin only)."""
    try:
        return task_monitor.health_check()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting task system health: {str(e)}"
        )


@router.get("/metrics")
async def get_system_metrics(
    current_user: User = Depends(get_current_admin_user),
) -> dict[str, Any]:
    """Get comprehensive system metrics (admin only)."""
    try:
        return task_monitor.get_system_metrics()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting system metrics: {str(e)}"
        )


@router.get("/failed")
async def get_failed_tasks(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of tasks to return"),
    current_user: User = Depends(get_current_admin_user),
) -> list[dict[str, Any]]:
    """Get list of failed tasks (admin only)."""
    try:
        return task_monitor.get_failed_tasks(limit=limit)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting failed tasks: {str(e)}"
        )


@router.get("/history")
async def get_task_history(
    task_name: Optional[str] = Query(None, description="Filter by task name"),
    status: Optional[str] = Query(None, description="Filter by task status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of tasks to return"),
    current_user: User = Depends(get_current_admin_user),
) -> list[dict[str, Any]]:
    """Get task execution history (admin only)."""
    try:
        return task_monitor.get_task_history(
            task_name=task_name,
            status=status,
            limit=limit,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting task history: {str(e)}"
        )


@router.post("/purge/{queue_name}", response_model=MessageResponse)
async def purge_queue(
    queue_name: str,
    current_user: User = Depends(get_current_admin_user),
) -> MessageResponse:
    """Purge all tasks from a queue (admin only)."""
    allowed_queues = ["video_processing", "file_upload", "notifications", "cleanup"]
    
    if queue_name not in allowed_queues:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid queue name. Allowed queues: {allowed_queues}"
        )
    
    try:
        purged_count = task_monitor.purge_queue(queue_name)
        
        return MessageResponse(
            message=f"Purged {purged_count} tasks from queue {queue_name}",
            success=True,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error purging queue: {str(e)}"
        )


@router.post("/trigger/cleanup", response_model=MessageResponse)
async def trigger_cleanup_task(
    current_user: User = Depends(get_current_admin_user),
) -> MessageResponse:
    """Manually trigger cleanup task (admin only)."""
    try:
        task_result = cleanup_expired_upload_sessions.delay()
        
        return MessageResponse(
            message=f"Cleanup task triggered with ID: {task_result.id}",
            success=True,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error triggering cleanup task: {str(e)}"
        )


@router.post("/trigger/process-video/{video_id}", response_model=MessageResponse)
async def trigger_video_processing(
    video_id: str,
    current_user: User = Depends(get_current_admin_user),
) -> MessageResponse:
    """Manually trigger video processing task (admin only)."""
    try:
        task_result = process_uploaded_video.delay(video_id)
        
        return MessageResponse(
            message=f"Video processing task triggered with ID: {task_result.id}",
            success=True,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error triggering video processing: {str(e)}"
        )
