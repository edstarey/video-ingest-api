"""Celery application configuration."""

from __future__ import annotations

import os
from typing import Any

from celery import Celery
from celery.signals import worker_init, worker_shutdown

from app.core.config import get_settings

settings = get_settings()

# Create Celery instance
celery_app = Celery(
    "video_ingest",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.video_processing",
        "app.tasks.file_upload",
        "app.tasks.notifications",
        "app.tasks.cleanup",
    ],
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task routing
    task_routes={
        "app.tasks.video_processing.*": {"queue": "video_processing"},
        "app.tasks.file_upload.*": {"queue": "file_upload"},
        "app.tasks.notifications.*": {"queue": "notifications"},
        "app.tasks.cleanup.*": {"queue": "cleanup"},
    },
    
    # Task execution settings
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    
    # Result backend settings
    result_expires=3600,  # 1 hour
    result_backend_transport_options={
        "master_name": "mymaster",
        "retry_on_timeout": True,
    },
    
    # Worker settings
    worker_max_tasks_per_child=1000,
    worker_disable_rate_limits=False,
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # Beat schedule for periodic tasks
    beat_schedule={
        "cleanup-expired-sessions": {
            "task": "app.tasks.cleanup.cleanup_expired_upload_sessions",
            "schedule": 300.0,  # Every 5 minutes
        },
        "cleanup-failed-uploads": {
            "task": "app.tasks.cleanup.cleanup_failed_uploads",
            "schedule": 3600.0,  # Every hour
        },
        "generate-analytics": {
            "task": "app.tasks.cleanup.generate_daily_analytics",
            "schedule": 86400.0,  # Daily
        },
    },
)

# Task priority levels
class TaskPriority:
    """Task priority constants."""
    CRITICAL = 9
    HIGH = 7
    NORMAL = 5
    LOW = 3
    BACKGROUND = 1


@worker_init.connect
def worker_init_handler(sender: Any = None, **kwargs: Any) -> None:
    """Initialize worker resources."""
    print(f"Worker {sender} initializing...")
    
    # Initialize database connections, S3 clients, etc.
    # This runs once per worker process
    

@worker_shutdown.connect
def worker_shutdown_handler(sender: Any = None, **kwargs: Any) -> None:
    """Cleanup worker resources."""
    print(f"Worker {sender} shutting down...")
    
    # Cleanup resources
    

def get_celery_app() -> Celery:
    """Get the Celery application instance."""
    return celery_app


# Task decorators for common patterns
def video_task(func):
    """Decorator for video processing tasks."""
    return celery_app.task(
        bind=True,
        autoretry_for=(Exception,),
        retry_kwargs={"max_retries": 3, "countdown": 60},
        queue="video_processing",
    )(func)


def upload_task(func):
    """Decorator for file upload tasks."""
    return celery_app.task(
        bind=True,
        autoretry_for=(Exception,),
        retry_kwargs={"max_retries": 5, "countdown": 30},
        queue="file_upload",
    )(func)


def notification_task(func):
    """Decorator for notification tasks."""
    return celery_app.task(
        bind=True,
        autoretry_for=(Exception,),
        retry_kwargs={"max_retries": 3, "countdown": 10},
        queue="notifications",
    )(func)


def cleanup_task(func):
    """Decorator for cleanup tasks."""
    return celery_app.task(
        bind=True,
        autoretry_for=(Exception,),
        retry_kwargs={"max_retries": 2, "countdown": 300},
        queue="cleanup",
    )(func)


# Health check task
@celery_app.task(name="health_check")
def health_check() -> dict[str, Any]:
    """Health check task for monitoring."""
    return {
        "status": "healthy",
        "worker_id": os.getpid(),
        "timestamp": celery_app.now(),
    }
