"""
Agent 定制路线工具
"""
from langchain_core.tools import tool

from agent_service.adapters.wanlv.clients import RouteBackendClient
from agent_service.adapters.wanlv.manifests.tool_manifest import GENERATE_AGENT_ROUTE_GEO
from agent_service.core.tools.external_invoker import ExternalToolInvoker
from pojo.dto.agent_route_dto import AgentRouteBaseDTO, GenerateAgentRouteGeoRequestDTO

route_client = RouteBackendClient()
route_invoker = ExternalToolInvoker(client=route_client, domain="wanlv.route")


def _call_route_backend(request_dto: AgentRouteBaseDTO) -> str:
    return route_invoker.invoke(request_dto)


@tool(description=GENERATE_AGENT_ROUTE_GEO.description)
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
