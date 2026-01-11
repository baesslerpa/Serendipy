"""Main API router combining all endpoints."""

from fastapi import APIRouter

from app.api import admin, documents, index, search

# Create main router with API prefix
api_router = APIRouter(prefix="/api/v1")

# Include all sub-routers
api_router.include_router(search.router)
api_router.include_router(index.router)
api_router.include_router(documents.router)
api_router.include_router(admin.router)
