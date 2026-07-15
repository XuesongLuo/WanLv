from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import AppException, app_exception_handler, generic_exception_handler
from app.db.bootstrap import init_database_and_legacy_schema
from app.db.schema import init_business_schema
from app.db.session import check_database_connection


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_database_and_legacy_schema()
    check_database_connection(raise_on_error=False)
    init_business_schema()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
    debug=settings.app_debug,
)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "status": "ok",
        "docs": f"{settings.api_prefix}/health",
    }
