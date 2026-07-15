from importlib import import_module
from typing import Any

from agent_service.core.tools.external_manifest_provider import ExternalManifestUnavailableError


def normalize_adapter_name(adapter_name: str | None) -> str:
    normalized = str(adapter_name or "").strip().lower().replace("-", "_")
    if not normalized:
        return ""
    if not all(char.isalnum() or char == "_" for char in normalized):
        raise ValueError(f"Invalid adapter name: {adapter_name}")
    return normalized


def import_adapter_module(adapter_name: str | None, module_suffix: str):
    normalized = normalize_adapter_name(adapter_name)
    if not normalized:
        return None
    return import_module(f"agent_service.adapters.{normalized}.{module_suffix}")


def get_adapter_attr(adapter_name: str | None, module_suffix: str, attr_name: str, default: Any = None) -> Any:
    try:
        module = import_adapter_module(adapter_name, module_suffix)
    except (ModuleNotFoundError, ExternalManifestUnavailableError):
        return default
    if module is None:
        return default
    return getattr(module, attr_name, default)


def load_adapter_tools(adapter_name: str | None) -> list:
    try:
        module = import_adapter_module(adapter_name, "tools")
    except ExternalManifestUnavailableError:
        return []
    if module is None:
        return []
    get_tools = getattr(module, "get_tools", None)
    if callable(get_tools):
        return list(get_tools())
    return list(getattr(module, "__all_tools__", []))


def load_adapter_external_tool_manifest(adapter_name: str | None) -> dict:
    normalized = normalize_adapter_name(adapter_name)
    if not normalized:
        return {}
    try:
        module = import_adapter_module(normalized, "manifests.tool_manifest")
    except (ModuleNotFoundError, ExternalManifestUnavailableError):
        return {}

    get_manifest = getattr(module, "get_external_tool_manifest", None)
    if callable(get_manifest):
        return dict(get_manifest())

    legacy_get_manifest = getattr(module, f"get_{normalized}_external_tool_manifest", None)
    if callable(legacy_get_manifest):
        return dict(legacy_get_manifest())

    return dict(getattr(module, "EXTERNAL_TOOL_MANIFEST", {}))


def load_adapter_request_context_headers(adapter_name: str | None) -> list[str]:
    get_headers = get_adapter_attr(adapter_name, "capabilities", "get_request_context_headers")
    if callable(get_headers):
        return list(get_headers())
    return []
