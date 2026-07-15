from fastapi import APIRouter

from app.api.routes.agent import router as agent_router
from app.api.routes.health import router as health_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.map import router as map_router
from app.api.routes.profiles import router as profiles_router
from app.api.routes.reservation import router as reservation_router
from app.api.routes.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(knowledge_router, tags=["knowledge"])
api_router.include_router(map_router, tags=["map"])
api_router.include_router(reservation_router, tags=["reservation"])
api_router.include_router(users_router, tags=["user"])
api_router.include_router(profiles_router, tags=["profile"])
api_router.include_router(agent_router, tags=["agent"])
