from fastapi import APIRouter

from app.core.config import settings
from app.core.response import success_response
from app.db.session import check_database_connection
from app.schemas.common import HealthCheckResponse, ReadyCheckResponse

router = APIRouter()


@router.get("/health")
async def health_check():
    return success_response(
        HealthCheckResponse(
            service=settings.app_name,
            env=settings.app_env,
            status="ok",
        ).model_dump()
    )


@router.get("/ready")
async def ready_check():
    db_ok, db_message = check_database_connection(raise_on_error=False)
    status = "ready" if db_ok else "degraded"
    return success_response(
        ReadyCheckResponse(
            service=settings.app_name,
            env=settings.app_env,
            status=status,
            database_ok=db_ok,
            database_message=db_message,
        ).model_dump()
    )
