"""
景点预约工具
"""
from langchain_core.tools import tool

from agent_service.adapters.wanlv.clients import ReservationBackendClient
from agent_service.adapters.wanlv.manifests.tool_manifest import (
    CANCEL_AGENT_RESERVATION_ORDER,
    CREATE_AGENT_RESERVATION_ORDER,
    LIST_ENABLED_RESERVATION_SPOTS,
    LIST_RECENT_RESERVATION_ORDERS,
    MATCH_RESERVATION_SLOT,
    RECOMMEND_RESERVATION_SLOTS,
    SEARCH_RESERVATION_SPOTS,
)
from agent_service.core.tools.external_invoker import ExternalToolInvoker
from pojo.dto.spot_reservation_dto import (
    CancelAgentReservationOrderRequestDTO,
    CreateAgentReservationOrderRequestDTO,
    ListEnabledReservationSpotsRequestDTO,
    ListRecentReservationOrdersRequestDTO,
    MatchReservationSlotRequestDTO,
    RecommendReservationSlotsRequestDTO,
    SearchReservationSpotsRequestDTO,
    SpotReservationBaseDTO,
)

reservation_client = ReservationBackendClient()
reservation_invoker = ExternalToolInvoker(client=reservation_client, domain="wanlv.reservation")


def _call_reservation_backend(request_dto: SpotReservationBaseDTO) -> str:
    return reservation_invoker.invoke(request_dto)


@tool(description=SEARCH_RESERVATION_SPOTS.description)
def search_reservation_spots(keyword: str, scenicAreaId: int | None = None) -> str:
    request_dto = SearchReservationSpotsRequestDTO.from_tool_args(keyword, scenicAreaId)
    return _call_reservation_backend(request_dto)


@tool(description=LIST_ENABLED_RESERVATION_SPOTS.description)
def list_enabled_reservation_spots(
    scenicAreaId: int | None = None,
    keyword: str | None = None,
) -> str:
    request_dto = ListEnabledReservationSpotsRequestDTO.from_tool_args(
        scenicAreaId=scenicAreaId,
        keyword=keyword,
    )
    return _call_reservation_backend(request_dto)


@tool(description=MATCH_RESERVATION_SLOT.description)
def match_reservation_slot(
    spotId: int,
    visitDate: str,
    targetTime: str | None = None,
    visitorCount: int = 1,
) -> str:
    request_dto = MatchReservationSlotRequestDTO.from_tool_args(
        spotId=spotId,
        visitDate=visitDate,
        targetTime=targetTime,
        visitorCount=visitorCount,
    )
    return _call_reservation_backend(request_dto)


@tool(description=CREATE_AGENT_RESERVATION_ORDER.description)
def create_agent_reservation_order(
    userId: int,
    slotId: int,
    visitorCount: int,
    visitors: list[dict] | None = None,
    agentSessionCode: str | None = None,
    clientRequestId: str | None = None,
    remark: str | None = None,
) -> str:
    request_dto = CreateAgentReservationOrderRequestDTO.from_tool_args(
        userId=userId,
        slotId=slotId,
        visitorCount=visitorCount,
        visitors=visitors,
        agentSessionCode=agentSessionCode,
        clientRequestId=clientRequestId,
        remark=remark,
    )
    return _call_reservation_backend(request_dto)


@tool(description=LIST_RECENT_RESERVATION_ORDERS.description)
def list_recent_reservation_orders(
    userId: int,
    status: str | None = None,
    limit: int = 5,
) -> str:
    request_dto = ListRecentReservationOrdersRequestDTO.from_tool_args(
        userId=userId,
        status=status,
        limit=limit,
    )
    return _call_reservation_backend(request_dto)


@tool(description=RECOMMEND_RESERVATION_SLOTS.description)
def recommend_reservation_slots(
    spotId: int,
    startDate: str,
    days: int = 7,
    targetTime: str | None = None,
    visitorCount: int = 1,
    limit: int = 5,
) -> str:
    request_dto = RecommendReservationSlotsRequestDTO.from_tool_args(
        spotId=spotId,
        startDate=startDate,
        days=days,
        targetTime=targetTime,
        visitorCount=visitorCount,
        limit=limit,
    )
    return _call_reservation_backend(request_dto)


@tool(description=CANCEL_AGENT_RESERVATION_ORDER.description)
def cancel_agent_reservation_order(
    reservationNo: str,
    userId: int,
    cancelReason: str | None = None,
) -> str:
    request_dto = CancelAgentReservationOrderRequestDTO.from_tool_args(
        reservationNo=reservationNo,
        userId=userId,
        cancelReason=cancelReason,
    )
    return _call_reservation_backend(request_dto)
