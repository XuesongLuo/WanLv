from __future__ import annotations

from typing import Any

from agent_service.adapters.wanlv.clients.request_context import get_backend_request_context
from utils.config_handler import agent_conf, get_agent_service_metadata
from utils.http_request_tool import request_json


class WanlvBackendClient:
    """Shared backend request helper for Wanlv adapter clients."""

    backend_prefix_key: str = ""
    backend_fallback_config_key: str = ""
    default_api_prefix: str = "/"

    def get_backend_config(self) -> dict[str, Any]:
        backend_conf = agent_conf.get("backend", {})
        api_prefix_conf = agent_conf.get("backend_api_prefix", {})
        feature_conf = agent_conf.get(self.backend_fallback_config_key, {})
        base_url = backend_conf.get("base_url") or feature_conf.get(
            "base_url", "http://127.0.0.1:8081/api/v1"
        )
        api_prefix = api_prefix_conf.get(self.backend_prefix_key) or feature_conf.get(
            "api_prefix", self.default_api_prefix
        )
        timeout = backend_conf.get("timeout") or feature_conf.get("timeout", 10)

        return {
            "base_url": base_url,
            "api_prefix": api_prefix.rstrip("/"),
            "timeout": timeout,
        }

    def get_backend_headers(self) -> dict[str, str]:
        service_meta = get_agent_service_metadata()
        headers = {
            "X-Agent-Service": str(service_meta["service_name"]),
            "X-Agent-Protocol-Version": str(service_meta["protocol_version"]),
            "X-Agent-Adapter": str(service_meta["adapter_code"]),
        }
        request_context = get_backend_request_context()
        if request_context is None:
            return headers

        if request_context.session_code:
            headers["X-Agent-Session-Code"] = str(request_context.session_code)
        if request_context.tenant_id:
            headers["X-Agent-Tenant-Id"] = str(request_context.tenant_id)
        if request_context.app_code:
            headers["X-Agent-App-Code"] = str(request_context.app_code)
        if request_context.assistant_code:
            headers["X-Agent-Assistant-Code"] = str(request_context.assistant_code)
        if request_context.channel:
            headers["X-Agent-Channel"] = str(request_context.channel)
        if request_context.end_user_id:
            headers["X-Agent-End-User-Id"] = str(request_context.end_user_id)
        if request_context.user_id is not None:
            headers["X-Agent-User-Id"] = str(request_context.user_id)
        if request_context.scenic_area_id is not None:
            headers["X-Agent-Scenic-Area-Id"] = str(request_context.scenic_area_id)
        return headers

    def request_backend(
        self,
        *,
        method: str,
        backend_path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        conf = self.get_backend_config()
        full_path = f"{conf['api_prefix']}{backend_path}"
        headers = self.get_backend_headers()
        if extra_headers:
            headers.update(extra_headers)
        return request_json(
            method=method,
            base_url=conf["base_url"],
            path=full_path,
            params=params,
            json_body=json_body,
            headers=headers,
            timeout=conf["timeout"],
        )

    def request_invocation(self, invocation) -> dict[str, Any]:
        return self.request_backend(
            method=invocation.method,
            backend_path=invocation.path,
            params=invocation.params,
            json_body=invocation.json_body,
            extra_headers={"X-Agent-Tool-Operation": invocation.operation_name or "ExternalToolInvocation"},
        )
