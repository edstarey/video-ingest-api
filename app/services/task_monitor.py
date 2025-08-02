"""Task monitoring and management service."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Optional

from celery import states
from celery.result import AsyncResult

from app.core.celery_app import celery_app

logger = logging.getLogger(__name__)


class TaskMonitor:
    """Service for monitoring and managing Celery tasks."""

    def __init__(self):
        """Initialize task monitor."""
        self.celery_app = celery_app

    def get_task_status(self, task_id: str) -> dict[str, Any]:
        """Get status of a specific task."""
        try:
            result = AsyncResult(task_id, app=self.celery_app)
            
            status_info = {
                "task_id": task_id,
                "status": result.status,
                "result": result.result if result.ready() else None,
                "traceback": result.traceback if result.failed() else None,
                "date_done": result.date_done.isoformat() if result.date_done else None,
            }
            
            # Add progress info if available
            if result.status == "PROGRESS" and isinstance(result.result, dict):
                status_info.update({
                    "current": result.result.get("current", 0),
                    "total": result.result.get("total", 100),
                    "progress_message": result.result.get("status", ""),
                })
            
            return status_info
            
        except Exception as e:
            logger.error(f"Error getting task status for {task_id}: {e}")
            return {
                "task_id": task_id,
                "status": "ERROR",
                "error": str(e),
            }

    def cancel_task(self, task_id: str, terminate: bool = False) -> bool:
        """Cancel a running task."""
        try:
            self.celery_app.control.revoke(task_id, terminate=terminate)
            return True
        except Exception as e:
            logger.error(f"Error canceling task {task_id}: {e}")
            return False

    def get_worker_stats(self) -> dict[str, Any]:
        """Get statistics about Celery workers."""
        try:
            # Get active workers
            inspect = self.celery_app.control.inspect()
            
            stats = inspect.stats()
            active = inspect.active()
            reserved = inspect.reserved()
            scheduled = inspect.scheduled()
            
            worker_info = {}
            
            if stats:
                for worker_name, worker_stats in stats.items():
                    worker_info[worker_name] = {
                        "status": "online",
                        "pool": worker_stats.get("pool", {}),
                        "total_tasks": worker_stats.get("total", {}),
                        "active_tasks": len(active.get(worker_name, [])) if active else 0,
                        "reserved_tasks": len(reserved.get(worker_name, [])) if reserved else 0,
                        "scheduled_tasks": len(scheduled.get(worker_name, [])) if scheduled else 0,
                    }
            
            return {
                "workers": worker_info,
                "total_workers": len(worker_info),
                "online_workers": len([w for w in worker_info.values() if w["status"] == "online"]),
            }
            
        except Exception as e:
            logger.error(f"Error getting worker stats: {e}")
            return {"error": str(e)}

    def get_queue_stats(self) -> dict[str, Any]:
        """Get statistics about task queues."""
        try:
            inspect = self.celery_app.control.inspect()
            
            # Get active and reserved tasks
            active = inspect.active() or {}
            reserved = inspect.reserved() or {}
            
            queue_stats = {
                "video_processing": {"active": 0, "reserved": 0},
                "file_upload": {"active": 0, "reserved": 0},
                "notifications": {"active": 0, "reserved": 0},
                "cleanup": {"active": 0, "reserved": 0},
            }
            
            # Count tasks by queue
            for worker_tasks in active.values():
                for task in worker_tasks:
                    queue = task.get("delivery_info", {}).get("routing_key", "default")
                    if queue in queue_stats:
                        queue_stats[queue]["active"] += 1
            
            for worker_tasks in reserved.values():
                for task in worker_tasks:
                    queue = task.get("delivery_info", {}).get("routing_key", "default")
                    if queue in queue_stats:
                        queue_stats[queue]["reserved"] += 1
            
            return queue_stats
            
        except Exception as e:
            logger.error(f"Error getting queue stats: {e}")
            return {"error": str(e)}

    def get_failed_tasks(self, limit: int = 100) -> list[dict[str, Any]]:
        """Get list of failed tasks."""
        try:
            # This would typically require a result backend that stores task history
            # For now, return empty list
            return []
            
        except Exception as e:
            logger.error(f"Error getting failed tasks: {e}")
            return []

    def retry_failed_task(self, task_id: str) -> bool:
        """Retry a failed task."""
        try:
            result = AsyncResult(task_id, app=self.celery_app)
            
            if result.failed():
                # Get original task info
                task_name = result.name
                task_args = result.args
                task_kwargs = result.kwargs
                
                # Submit new task
                new_result = self.celery_app.send_task(
                    task_name,
                    args=task_args,
                    kwargs=task_kwargs,
                )
                
                logger.info(f"Retried failed task {task_id} as {new_result.id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error retrying task {task_id}: {e}")
            return False

    def purge_queue(self, queue_name: str) -> int:
        """Purge all tasks from a queue."""
        try:
            purged = self.celery_app.control.purge()
            return purged
        except Exception as e:
            logger.error(f"Error purging queue {queue_name}: {e}")
            return 0

    def get_task_history(
        self,
        task_name: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get task execution history."""
        try:
            # This would require a persistent task result backend
            # For now, return empty list
            return []
            
        except Exception as e:
            logger.error(f"Error getting task history: {e}")
            return []

    def health_check(self) -> dict[str, Any]:
        """Perform health check on Celery system."""
        try:
            # Check if workers are responding
            inspect = self.celery_app.control.inspect()
            ping_result = inspect.ping(timeout=5)
            
            if not ping_result:
                return {
                    "status": "unhealthy",
                    "error": "No workers responding",
                }
            
            # Check broker connectivity
            try:
                self.celery_app.control.inspect().stats()
                broker_status = "healthy"
            except Exception:
                broker_status = "unhealthy"
            
            # Get basic stats
            worker_stats = self.get_worker_stats()
            queue_stats = self.get_queue_stats()
            
            return {
                "status": "healthy",
                "broker_status": broker_status,
                "workers": worker_stats,
                "queues": queue_stats,
                "timestamp": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Error in health check: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    def get_system_metrics(self) -> dict[str, Any]:
        """Get system-wide metrics."""
        try:
            # Get worker and queue stats
            worker_stats = self.get_worker_stats()
            queue_stats = self.get_queue_stats()
            
            # Calculate totals
            total_active = sum(queue["active"] for queue in queue_stats.values() if isinstance(queue, dict))
            total_reserved = sum(queue["reserved"] for queue in queue_stats.values() if isinstance(queue, dict))
            
            return {
                "workers": worker_stats,
                "queues": queue_stats,
                "totals": {
                    "active_tasks": total_active,
                    "reserved_tasks": total_reserved,
                    "total_pending": total_active + total_reserved,
                },
                "timestamp": datetime.utcnow().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {"error": str(e)}


# Global task monitor instance
task_monitor = TaskMonitor()
