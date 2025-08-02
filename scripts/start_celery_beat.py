#!/usr/bin/env python3
"""Start Celery beat scheduler for periodic tasks."""

import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.celery_app import celery_app


def main():
    """Start Celery beat scheduler."""
    # Beat arguments
    beat_args = [
        "beat",
        "--loglevel=INFO",
        "--schedule=/tmp/celerybeat-schedule",
        "--pidfile=/tmp/celerybeat.pid",
    ]
    
    print("Starting Celery beat scheduler...")
    print(f"Broker: {celery_app.conf.broker_url}")
    print("Periodic tasks:")
    for name, task in celery_app.conf.beat_schedule.items():
        print(f"  - {name}: {task['task']} (every {task['schedule']}s)")
    
    # Start beat
    celery_app.start(beat_args)


if __name__ == "__main__":
    main()
