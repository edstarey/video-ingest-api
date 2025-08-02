#!/usr/bin/env python3
"""Start Celery worker for video processing."""

import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.celery_app import celery_app


def main():
    """Start Celery worker."""
    # Set environment variables if not set
    os.environ.setdefault("CELERY_WORKER_LOGLEVEL", "INFO")
    os.environ.setdefault("CELERY_WORKER_CONCURRENCY", "4")
    
    # Worker arguments
    worker_args = [
        "worker",
        "--loglevel=INFO",
        "--concurrency=4",
        "--queues=video_processing,file_upload,notifications,cleanup",
        "--hostname=worker@%h",
        "--time-limit=3600",  # 1 hour hard time limit
        "--soft-time-limit=3300",  # 55 minutes soft time limit
        "--max-tasks-per-child=1000",
        "--prefetch-multiplier=1",
        "--without-gossip",
        "--without-mingle",
        "--without-heartbeat",
    ]
    
    print("Starting Celery worker...")
    print(f"Broker: {celery_app.conf.broker_url}")
    print(f"Backend: {celery_app.conf.result_backend}")
    print(f"Queues: video_processing, file_upload, notifications, cleanup")
    
    # Start worker
    celery_app.worker_main(worker_args)


if __name__ == "__main__":
    main()
