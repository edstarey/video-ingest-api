"""Main API router configuration."""

from fastapi import APIRouter

# Import route modules
from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.uploads import router as uploads_router
from app.api.v1.users import router as users_router
from app.api.v1.videos import router as videos_router

api_router = APIRouter()


# Health check endpoint
@api_router.get("/health")
async def api_health() -> dict[str, str]:
    """API health check endpoint."""
    return {"status": "healthy", "api_version": "v1"}


# Include route modules
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["authentication"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(videos_router, prefix="/videos", tags=["videos"])
api_router.include_router(uploads_router, prefix="/uploads", tags=["uploads"])
api_router.include_router(tasks_router, prefix="/tasks", tags=["task-monitoring"])
