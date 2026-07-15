from agent_service.adapters.wanlv.tools.reservation_tools import (
    cancel_agent_reservation_order,
    create_agent_reservation_order,
    list_enabled_reservation_spots,
    list_recent_reservation_orders,
    match_reservation_slot,
    recommend_reservation_slots,
    search_reservation_spots,
)
from agent_service.adapters.wanlv.tools.route_tools import generate_agent_route_geo

__all_tools__ = [
    search_reservation_spots,
    list_enabled_reservation_spots,
    match_reservation_slot,
    create_agent_reservation_order,
    list_recent_reservation_orders,
    recommend_reservation_slots,
    cancel_agent_reservation_order,
    generate_agent_route_geo,
]


def get_tools() -> list:
    return list(__all_tools__)


__all__ = [
    "cancel_agent_reservation_order",
    "create_agent_reservation_order",
    "generate_agent_route_geo",
    "list_enabled_reservation_spots",
    "list_recent_reservation_orders",
    "match_reservation_slot",
    "recommend_reservation_slots",
    "search_reservation_spots",
]
