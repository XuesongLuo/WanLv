from __future__ import annotations

from pojo.dto.spot_reservation_dto import SpotReservationBaseDTO

from agent_service.adapters.wanlv.clients.backend_client import WanlvBackendClient


class ReservationBackendClient(WanlvBackendClient):
    backend_prefix_key = "reservation"
    backend_fallback_config_key = "reservation_backend"
    default_api_prefix = "/reservation/agent"

    def request_dto(self, request_dto: SpotReservationBaseDTO) -> dict:
        return self.request_invocation(request_dto.to_backend_invocation())
