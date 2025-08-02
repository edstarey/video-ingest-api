"""Notification background tasks."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

import httpx

from app.core.celery_app import notification_task
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@notification_task
def send_processing_notification(
    self,
    video_id: str,
    status: str,
    message: str,
    user_id: Optional[str] = None,
) -> dict[str, Any]:
    """Send notification about video processing status."""
    logger.info(f"Sending processing notification for video {video_id}: {status}")
    
    try:
        # Get user info if not provided
        if not user_id:
            video = _get_video_sync(video_id)
            if video:
                user_id = str(video.owner_id)
        
        if not user_id:
            raise ValueError("Could not determine user for notification")
        
        user = _get_user_sync(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")
        
        # Send email notification
        email_sent = False
        if settings.smtp_enabled and user.email:
            email_sent = _send_email_notification_sync(
                to_email=user.email,
                subject=f"Video Processing {status.title()}",
                template="video_processing",
                context={
                    "user_name": user.full_name,
                    "video_id": video_id,
                    "status": status,
                    "message": message,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            )

        # Send webhook notification
        webhook_sent = False
        if settings.webhook_url:
            webhook_sent = _send_webhook_notification_sync(
                webhook_url=settings.webhook_url,
                payload={
                    "event": "video.processing.status",
                    "video_id": video_id,
                    "user_id": user_id,
                    "status": status,
                    "message": message,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            )
        
        # Store notification in database
        _create_notification_sync(
            user_id=user_id,
            type="video_processing",
            title=f"Video Processing {status.title()}",
            message=message,
            metadata={
                "video_id": video_id,
                "status": status,
            },
        )
        
        return {
            "video_id": video_id,
            "user_id": user_id,
            "status": status,
            "email_sent": email_sent,
            "webhook_sent": webhook_sent,
        }
    
    except Exception as e:
        logger.error(f"Error sending notification for video {video_id}: {e}")
        raise


@notification_task
def send_upload_notification(
    self,
    upload_session_id: str,
    status: str,
    message: str,
) -> dict[str, Any]:
    """Send notification about upload status."""
    logger.info(f"Sending upload notification for session {upload_session_id}: {status}")
    
    try:
        upload_session = _get_upload_session_sync(upload_session_id)
        if not upload_session:
            raise ValueError(f"Upload session {upload_session_id} not found")
        
        # Get user from video
        video = _get_video_sync(str(upload_session.video_id))
        if not video:
            raise ValueError("Video not found for upload session")
        
        user = _get_user_sync(str(video.owner_id))
        if not user:
            raise ValueError("User not found")
        
        # Send notification
        return send_processing_notification.delay(
            video_id=str(upload_session.video_id),
            status=status,
            message=message,
            user_id=str(video.owner_id),
        )
    
    except Exception as e:
        logger.error(f"Error sending upload notification for session {upload_session_id}: {e}")
        raise


@notification_task
def send_email_notification(
    self,
    to_email: str,
    subject: str,
    template: str,
    context: dict[str, Any],
) -> dict[str, Any]:
    """Send email notification."""
    logger.info(f"Sending email to {to_email}: {subject}")
    
    try:
        if not settings.smtp_enabled:
            logger.warning("SMTP not enabled, skipping email")
            return {"status": "skipped", "reason": "smtp_disabled"}
        
        success = _send_email_notification_sync(to_email, subject, template, context)
        
        return {
            "to_email": to_email,
            "subject": subject,
            "status": "sent" if success else "failed",
        }
    
    except Exception as e:
        logger.error(f"Error sending email to {to_email}: {e}")
        raise


@notification_task
def send_webhook_notification(
    self,
    webhook_url: str,
    payload: dict[str, Any],
    headers: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """Send webhook notification."""
    logger.info(f"Sending webhook to {webhook_url}")
    
    try:
        success = _send_webhook_notification_sync(webhook_url, payload, headers)
        
        return {
            "webhook_url": webhook_url,
            "status": "sent" if success else "failed",
        }
    
    except Exception as e:
        logger.error(f"Error sending webhook to {webhook_url}: {e}")
        raise


@notification_task
def send_batch_notifications(
    self,
    notifications: list[dict[str, Any]],
) -> dict[str, Any]:
    """Send multiple notifications in batch."""
    logger.info(f"Sending batch of {len(notifications)} notifications")
    
    results = []
    
    for notification in notifications:
        try:
            if notification["type"] == "email":
                result = send_email_notification.delay(
                    to_email=notification["to_email"],
                    subject=notification["subject"],
                    template=notification["template"],
                    context=notification["context"],
                )
            elif notification["type"] == "webhook":
                result = send_webhook_notification.delay(
                    webhook_url=notification["webhook_url"],
                    payload=notification["payload"],
                    headers=notification.get("headers"),
                )
            else:
                result = {"status": "unknown_type"}
            
            results.append(result)
        
        except Exception as e:
            logger.error(f"Error in batch notification: {e}")
            results.append({"status": "error", "error": str(e)})
    
    return {
        "total": len(notifications),
        "results": results,
        "success_count": sum(1 for r in results if r.get("status") == "sent"),
    }


# Helper functions
def _send_email_notification_sync(
    to_email: str,
    subject: str,
    template: str,
    context: dict[str, Any],
) -> bool:
    """Send email notification using SMTP."""
    try:
        # This would integrate with your email service (SMTP, SendGrid, etc.)
        # For now, just log the email
        logger.info(f"EMAIL: To={to_email}, Subject={subject}, Template={template}")
        logger.info(f"EMAIL Context: {context}")
        
        # In a real implementation, you would:
        # 1. Load email template
        # 2. Render template with context
        # 3. Send via SMTP or email service
        
        return True
    
    except Exception as e:
        logger.error(f"Error sending email: {e}")
        return False


def _send_webhook_notification_sync(
    webhook_url: str,
    payload: dict[str, Any],
    headers: Optional[dict[str, str]] = None,
) -> bool:
    """Send webhook notification via HTTP POST."""
    try:
        default_headers = {
            "Content-Type": "application/json",
            "User-Agent": "VideoIngest/1.0",
        }
        
        if headers:
            default_headers.update(headers)
        
        # Add signature if webhook secret is configured
        if settings.webhook_secret:
            # Add HMAC signature for security
            import hmac
            import hashlib
            import json
            
            payload_str = json.dumps(payload, sort_keys=True)
            signature = hmac.new(
                settings.webhook_secret.encode(),
                payload_str.encode(),
                hashlib.sha256,
            ).hexdigest()
            default_headers["X-Webhook-Signature"] = f"sha256={signature}"
        
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                webhook_url,
                json=payload,
                headers=default_headers,
            )

            response.raise_for_status()
            logger.info(f"Webhook sent successfully to {webhook_url}")
            return True
    
    except Exception as e:
        logger.error(f"Error sending webhook to {webhook_url}: {e}")
        return False


# Synchronous database helper functions (need implementation)
def _get_video_sync(video_id: str):
    """Get video synchronously."""
    # Implementation needed
    return None


def _get_user_sync(user_id: str):
    """Get user synchronously."""
    # Implementation needed
    return None


def _get_upload_session_sync(upload_session_id: str):
    """Get upload session synchronously."""
    # Implementation needed
    return None


def _create_notification_sync(
    user_id: str,
    type: str,
    title: str,
    message: str,
    metadata: dict[str, Any],
) -> None:
    """Create notification record synchronously."""
    # Implementation needed
    pass
