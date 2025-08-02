"""Health check endpoints."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.utils import check_database_connection, get_database_info

router = APIRouter()


@router.get("/health/database")
async def database_health_check(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Check database health and connection."""
    try:
        is_connected = await check_database_connection(db)
        
        if not is_connected:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database connection failed"
            )
        
        db_info = await get_database_info(db)
        
        return {
            "status": "healthy",
            "database": db_info,
            "message": "Database is connected and operational"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database health check failed: {str(e)}"
        )


@router.get("/health/detailed")
async def detailed_health_check(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Detailed health check including database and system information."""
    try:
        # Database check
        db_connected = await check_database_connection(db)
        db_info = await get_database_info(db)
        
        # System information
        import psutil
        import platform
        
        system_info = {
            "platform": platform.system(),
            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "memory_available_gb": round(psutil.virtual_memory().available / (1024**3), 2),
            "disk_usage_percent": psutil.disk_usage('/').percent,
        }
        
        overall_status = "healthy" if db_connected else "unhealthy"
        
        return {
            "status": overall_status,
            "timestamp": "2024-01-01T00:00:00Z",  # Will be replaced with actual timestamp
            "database": db_info,
            "system": system_info,
            "services": {
                "database": "healthy" if db_connected else "unhealthy",
                "api": "healthy",
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Health check failed: {str(e)}"
        )
