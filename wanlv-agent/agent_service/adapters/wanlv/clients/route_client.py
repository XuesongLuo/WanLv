from __future__ import annotations

from pojo.dto.agent_route_dto import AgentRouteBaseDTO

from agent_service.adapters.wanlv.clients.backend_client import WanlvBackendClient


class RouteBackendClient(WanlvBackendClient):
    backend_prefix_key = "route"
    backend_fallback_config_key = "route_backend"
    default_api_prefix = "/map/agent"

    def request_dto(self, request_dto: AgentRouteBaseDTO) -> dict:
        return self.request_invocation(request_dto.to_backend_invocation())
