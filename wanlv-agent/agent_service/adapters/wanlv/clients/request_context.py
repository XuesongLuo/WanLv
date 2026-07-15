from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Iterator


@dataclass(slots=True)
class BackendRequestContext:
    session_code: str | None = None
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    user_id: int | None = None
    scenic_area_id: int | None = None


_backend_request_context: ContextVar[BackendRequestContext | None] = ContextVar(
    "wanlv_backend_request_context",
    default=None,
)


def get_backend_request_context() -> BackendRequestContext | None:
    return _backend_request_context.get()


@contextmanager
def backend_request_scope(context: BackendRequestContext) -> Iterator[None]:
    token = _backend_request_context.set(context)
    try:
        yield
    finally:
        _backend_request_context.reset(token)
