from fastapi import APIRouter

from app.api.routes import ai, analytics, auth, integrations, system, workspaces

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(workspaces.router)
api_router.include_router(analytics.router)
api_router.include_router(integrations.router)
api_router.include_router(ai.router)
