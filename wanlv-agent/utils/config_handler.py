"""
配置文件处理
yaml k:v
"""
import os

import yaml
from dotenv import load_dotenv

from agent_service.adapters.registry import load_adapter_external_tool_manifest, load_adapter_request_context_headers
from utils.path_tool import get_abs_path


load_dotenv(get_abs_path(".env"))


def resolve_agent_config_path(config_path: str | None = None) -> str:
    selected_path = config_path or os.getenv("AGENT_CONFIG_PATH") or os.getenv("WANLV_AGENT_CONFIG_PATH")
    return get_abs_path(selected_path or "config/agent.yml")


def load_rag_config(config_path: str = get_abs_path("config/rag.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_prompts_config(config_path: str = get_abs_path("config/prompts.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_chroma_config(config_path: str = get_abs_path("config/chroma.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_agent_config(config_path: str | None = None, encoding: str = "utf-8"):
    with open(resolve_agent_config_path(config_path), "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_mysql_config(config_path: str = get_abs_path("config/mysql.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


rag_conf = load_rag_config()
prompts_conf = load_prompts_config()
chroma_conf = load_chroma_config()
agent_conf = load_agent_config()
mysql_conf = load_mysql_config()


def get_active_embedding_provider() -> str:
    return rag_conf.get("embedding_provider", "local_huggingface")


def get_active_embedding_dimension() -> int | None:
    provider = get_active_embedding_provider()
    dimensions = rag_conf.get("embedding_dimensions", {})
    dimension = dimensions.get(provider)
    return None if dimension is None else int(dimension)


def get_agent_service_metadata() -> dict:
    service_conf = agent_conf.get("service", {})
    supported_features = service_conf.get(
        "supported_features",
        ["chat", "knowledge-train"],
    )
    return {
        "service_name": service_conf.get("name", "agent-service"),
        "protocol_version": service_conf.get("protocol_version", "v1"),
        "adapter_code": service_conf.get("adapter_code"),
        "default_assistant_code": service_conf.get("default_assistant_code"),
        "default_channel": service_conf.get("default_channel", "api"),
        "supported_features": supported_features,
    }


def get_agent_service_capabilities() -> dict:
    metadata = get_agent_service_metadata()
    service_conf = agent_conf.get("service", {})
    backend_prefixes = agent_conf.get("backend_api_prefix", {})
    enabled_external_toolkits = agent_conf.get("enabled_external_toolkits", [])
    supported_features = set(metadata.get("supported_features") or [])
    external_manifest_tools = []
    for toolkit in enabled_external_toolkits:
        external_manifest_tools.extend(load_adapter_external_tool_manifest(toolkit).keys())
    external_manifest_tools = sorted(set(external_manifest_tools))
    api_routes = {
        "health": "/health",
        "service_meta": "/service/meta",
        "service_capabilities": "/service/capabilities",
        "chat": "/chat",
        "clear_history": "/clear-history",
    }
    if "session-analysis" in supported_features:
        api_routes["session_analysis_trigger"] = "/session-analysis/trigger"
        api_routes["session_analysis_query"] = "/session-analysis/query"
        api_routes["analyze_session"] = "/analyze-session"
    if "session-bind" in supported_features:
        api_routes["session_bind"] = "/session/bind"
    if "knowledge-upload" in supported_features:
        api_routes["knowledge_upload"] = "/knowledge/upload"
    if "knowledge-train" in supported_features:
        api_routes["knowledge_train"] = "/knowledge/train"

    request_context_headers = [
        "X-Agent-Service",
        "X-Agent-Protocol-Version",
        "X-Agent-Adapter",
        "X-Agent-Session-Code",
        "X-Agent-Tenant-Id",
        "X-Agent-App-Code",
        "X-Agent-Assistant-Code",
        "X-Agent-Channel",
        "X-Agent-End-User-Id",
        "X-Agent-User-Id",
        "X-Agent-Tool-Operation",
    ]
    adapter_headers = []
    for adapter_name in [metadata.get("adapter_code"), *enabled_external_toolkits]:
        adapter_headers.extend(load_adapter_request_context_headers(adapter_name))
    request_context_headers.extend(header for header in sorted(set(adapter_headers)) if header not in request_context_headers)

    return {
        "service": metadata,
        "tools": {
            "core_builtin": ["rag_summarize", "get_current_datetime"],
            "enabled_external_toolkits": enabled_external_toolkits,
            "external_tool_protocol": "http_backend_invocation",
            "external_tool_manifest_provider": "python-back",
            "external_manifest_tools": external_manifest_tools,
        },
        "context": {
            "runtime_context_provider": "python-back",
            "retrieval_prefix_key": "retrieval_prefix",
        },
        "knowledge": {
            "source_provider": (chroma_conf.get("knowledge_source", {}) or {}).get("provider", "local_directory"),
            "fallback_provider": (chroma_conf.get("knowledge_source", {}) or {}).get("fallback_provider"),
            "local_fallback_path": chroma_conf.get("data_path", "data"),
            "train_target": "vector_store",
        },
        "api_routes": api_routes,
        "adapter_backends": {
            "reservation": backend_prefixes.get("reservation"),
            "route": backend_prefixes.get("route"),
        },
        "request_context_headers": request_context_headers,
    }

if __name__ == '__main__':
    print(type(rag_conf["tiktoken_enabled"]))
