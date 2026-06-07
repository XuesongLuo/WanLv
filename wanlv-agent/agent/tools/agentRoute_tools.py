"""
Agent 定制路线工具
"""
from typing import Any

from langchain_core.tools import tool

from pojo.dto.agent_route_dto import AgentRouteBaseDTO, GenerateAgentRouteGeoRequestDTO
from pojo.vo.agent_route_vo import AgentRouteBackendResponseVO, AgentRouteResponseVO
from utils.config_handler import agent_conf
from utils.http_request_tool import HttpRequestError, request_json
from utils.logger_handler import logger


def _get_route_config() -> dict[str, Any]:
    backend_conf = agent_conf.get("backend", {})
    api_prefix_conf = agent_conf.get("backend_api_prefix", {})
    route_conf = agent_conf.get("route_backend", {})
    base_url = backend_conf.get("base_url") or route_conf.get("base_url", "http://127.0.0.1:8080")
    api_prefix = api_prefix_conf.get("route") or route_conf.get("api_prefix", "/map/agent")
    timeout = backend_conf.get("timeout") or route_conf.get("timeout", 10)

    return {
        "base_url": base_url,
        "api_prefix": api_prefix.rstrip("/"),
        "timeout": timeout,
    }


def _tool_response(response: dict[str, Any]) -> str:
    return AgentRouteBackendResponseVO.backend_json(response)


def _error_response(msg: str, code: int = 500) -> str:
    # 统一错误返回封装，保证路线工具和后端响应结构一致。
    return AgentRouteResponseVO.error_json(msg=msg, code=code)


def _call_route_backend(request_dto: AgentRouteBaseDTO) -> str:
    validation_error = request_dto.validate_error()
    if validation_error:
        return _error_response(validation_error)

    conf = _get_route_config()
    full_path = f"{conf['api_prefix']}{request_dto.backend_path}"

    try:
        response = request_json(
            method=request_dto.backend_method,
            base_url=conf["base_url"],
            path=full_path,
            params=request_dto.to_query_params(),
            json_body=request_dto.to_json_body(),
            timeout=conf["timeout"],
        )
        return _tool_response(response)
    except HttpRequestError as e:
        logger.error(f"[agent route] 调用后端定制路线接口失败: {e}")
        return _error_response(str(e))


@tool(description="用于用户需要生成并保存定制化游览路线轨迹时调用。userId必填，使用附加上下文中的当前用户ID；scenicName为景区名称，spotNames为已排好序的景点名称数组且至少2个；routeName可选；roadTypes可选如['WALK']；snapToleranceMeters默认可不传；fallbackStrategy只能为DIRECT_SEGMENT或FAIL。普通路线建议先用rag_summarize确定游玩顺序，确认最终顺序后再调用本工具保存路线轨迹。成功时后端仅返回data=true，不返回geojson、spots或warnings。")
def generate_agent_route_geo(
        userId: int,
        scenicName: str,
        spotNames: list[str],
        routeName: str | None = None,
        roadTypes: list[str] | None = None,
        snapToleranceMeters: int | float | None = None,
        fallbackStrategy: str | None = None,
) -> str:
    request_dto = GenerateAgentRouteGeoRequestDTO.from_tool_args(
        userId=userId,
        scenicName=scenicName,
        spotNames=spotNames,
        routeName=routeName,
        roadTypes=roadTypes,
        snapToleranceMeters=snapToleranceMeters,
        fallbackStrategy=fallbackStrategy,
    )
    return _call_route_backend(request_dto)
