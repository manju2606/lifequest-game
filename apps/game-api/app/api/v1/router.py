from fastapi import APIRouter

from app.api.v1 import child, parents

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(parents.router)
api_router.include_router(child.router)
