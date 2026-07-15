from __future__ import annotations

import json
import os
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.request import urlopen

from agent_service.core.tools.external_tool_manifest import BackendInvocationSpec, ExternalToolSpec
from utils.path_tool import get_abs_path


class ExternalManifestUnavailableError(RuntimeError):
    pass


def _manifest_url() -> str:
    explicit = os.getenv("AGENT_EXTERNAL_TOOL_MANIFEST_URL")
    if explicit:
        return explicit.strip()
    base_url = os.getenv("AGENT_BACKEND_BASE_URL", "http://127.0.0.1:8081/api/v1")
    return f"{base_url.rstrip('/')}/agent/external-tools/manifest"


def _manifest_timeout() -> float:
    try:
        return max(float(os.getenv("AGENT_EXTERNAL_TOOL_MANIFEST_TIMEOUT", "10")), 0.1)
    except ValueError:
        return 10.0


def _manifest_cache_path() -> Path:
    explicit = os.getenv("AGENT_EXTERNAL_TOOL_MANIFEST_CACHE")
    if explicit:
        return Path(get_abs_path(explicit))
    return Path(tempfile.gettempdir()) / "WanLvSystem" / "external-tool-manifest.json"


@lru_cache(maxsize=1)
def load_external_tool_manifest() -> dict[str, ExternalToolSpec]:
    try:
        with urlopen(_manifest_url(), timeout=_manifest_timeout()) as response:
            payload = json.loads(response.read().decode("utf-8"))
        specs = _parse_manifest_payload(payload)
        _write_manifest_cache(payload)
        return specs
    except Exception as remote_error:
        try:
            payload = json.loads(_manifest_cache_path().read_text(encoding="utf-8"))
            return _parse_manifest_payload(payload)
        except Exception as cache_error:
            raise ExternalManifestUnavailableError(
                f"External tool manifest is unavailable from python-back and cache: {remote_error}"
            ) from cache_error


def _parse_manifest_payload(payload: dict[str, Any]) -> dict[str, ExternalToolSpec]:
    data = payload.get("data", payload)
    specs: dict[str, ExternalToolSpec] = {}
    for item in data.get("tools", []):
        backend = item["backend"]
        spec = ExternalToolSpec(
            name=item["name"],
            description=item["description"],
            backend=BackendInvocationSpec(
                method=backend["method"],
                path=backend["path"],
                use_json_body=bool(backend.get("use_json_body", False)),
            ),
            parameter_schema=dict(item.get("parameter_schema") or {}),
        )
        specs[spec.name] = spec
    if not specs:
        raise ExternalManifestUnavailableError("External tool manifest is empty")
    return specs


def _write_manifest_cache(payload: dict[str, Any]) -> None:
    cache_path = _manifest_cache_path()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = cache_path.with_suffix(f"{cache_path.suffix}.tmp")
    temporary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_path.replace(cache_path)


def require_external_tool_spec(name: str) -> ExternalToolSpec:
    try:
        return load_external_tool_manifest()[name]
    except KeyError as exc:
        raise ExternalManifestUnavailableError(f"External tool is absent from python-back manifest: {name}") from exc
