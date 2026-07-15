from collections.abc import Mapping

from fastapi import Request, status
from fastapi.responses import JSONResponse


class AppException(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: int = status.HTTP_400_BAD_REQUEST,
        details: Mapping[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = dict(details or {})


async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
    payload = {
        "code": exc.code,
        "msg": exc.message,
        "data": None,
    }
    if exc.details:
        payload["details"] = exc.details
    return JSONResponse(status_code=exc.code, content=payload)


async def generic_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "msg": "Internal server error",
            "data": None,
            "details": {"type": exc.__class__.__name__},
        },
    )

