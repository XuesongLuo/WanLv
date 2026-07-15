"""Core tool definitions and registration helpers."""

__all__ = ["get_default_middleware", "get_default_tools"]


def __getattr__(name: str):
    if name in __all__:
        from agent_service.core.tools.registry import get_default_middleware, get_default_tools

        return {
            "get_default_middleware": get_default_middleware,
            "get_default_tools": get_default_tools,
        }[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
