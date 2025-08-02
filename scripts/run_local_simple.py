#!/usr/bin/env python3
"""Run the API locally with SQLite (no external dependencies)."""

import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Set environment variables for local development
os.environ.update({
    # Use SQLite instead of PostgreSQL
    "DATABASE_URL": "sqlite+aiosqlite:///./video_ingest.db",
    
    # Disable features that require external services
    "REDIS_URL": "redis://localhost:6379/0",  # Will gracefully fail if Redis not available
    "AWS_ACCESS_KEY_ID": "test",
    "AWS_SECRET_ACCESS_KEY": "test", 
    "S3_BUCKET_NAME": "test-bucket",
    
    # Disable external notifications
    "SMTP_ENABLED": "false",
    "WEBHOOK_URL": "",
    
    # Set a secret key
    "SECRET_KEY": "dev-secret-key-change-in-production",
    
    # Development settings
    "ENVIRONMENT": "development",
    "DEBUG": "true",
})

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Video Ingest API in simple mode...")
    print("📊 Database: SQLite (./video_ingest.db)")
    print("🌐 API: http://localhost:8000")
    print("📚 Docs: http://localhost:8000/docs")
    print("❌ Background processing: Disabled (no Redis)")
    print()
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
