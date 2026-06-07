from __future__ import annotations

from contextvars import ContextVar, Token


_RUNTIME_CONTEXT: ContextVar[dict] = ContextVar("wanlv_agent_runtime_context", default={})


def get_runtime_context() -> dict:
    context = _RUNTIME_CONTEXT.get()
    return context if isinstance(context, dict) else {}


def set_runtime_context(context: dict | None) -> Token:
    return _RUNTIME_CONTEXT.set(dict(context or {}))


def reset_runtime_context(token: Token) -> None:
    _RUNTIME_CONTEXT.reset(token)
