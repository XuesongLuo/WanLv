from agent_service.adapters.registry import load_adapter_tools
from agent_service.core.tools.builtin_tools import get_current_datetime, rag_summarize
from agent_service.core.tools.middleware import dynamic_prompt_switch, log_before_model, monitor_tool
from utils.config_handler import agent_conf


def get_core_builtin_tools() -> list:
    return [
        rag_summarize,
        get_current_datetime,
    ]


def get_external_tools(toolkits: list[str] | None = None) -> list:
    selected_toolkits = toolkits if toolkits is not None else agent_conf.get("enabled_external_toolkits", [])
    tools = []
    for toolkit in selected_toolkits:
        tools.extend(load_adapter_tools(toolkit))
    return tools


def get_default_tools() -> list:
    return [
        *get_core_builtin_tools(),
        *get_external_tools(),
    ]


def get_default_middleware() -> list:
    return [monitor_tool, log_before_model, dynamic_prompt_switch]
