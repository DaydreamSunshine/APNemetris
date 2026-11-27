from fastapi import APIRouter

from app.api import importlaeufe, system

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router)
api_router.include_router(importlaeufe.router)
