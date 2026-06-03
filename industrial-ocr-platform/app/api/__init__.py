from fastapi import APIRouter
from app.api.endpoints import health, documents, tasks, dashboard

api_router = APIRouter()

# Register all endpoint routers here
api_router.include_router(health.router, prefix="/system", tags=["System"])
api_router.include_router(documents.router, prefix="/documents", tags=["Documents"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Background Tasks"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])