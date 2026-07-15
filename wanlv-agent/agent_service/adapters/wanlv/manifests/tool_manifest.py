"""Wanlv compatibility names backed by the python-back manifest.

Tourism tool descriptions, schemas, and backend mappings are owned by
python-back. This module only preserves existing imports while DTO/tool wrappers
are phased out.
"""

from agent_service.core.tools.external_manifest_provider import (
    load_external_tool_manifest,
    require_external_tool_spec,
)


SEARCH_RESERVATION_SPOTS = require_external_tool_spec("search_reservation_spots")
LIST_ENABLED_RESERVATION_SPOTS = require_external_tool_spec("list_enabled_reservation_spots")
MATCH_RESERVATION_SLOT = require_external_tool_spec("match_reservation_slot")
CREATE_AGENT_RESERVATION_ORDER = require_external_tool_spec("create_agent_reservation_order")
LIST_RECENT_RESERVATION_ORDERS = require_external_tool_spec("list_recent_reservation_orders")
RECOMMEND_RESERVATION_SLOTS = require_external_tool_spec("recommend_reservation_slots")
CANCEL_AGENT_RESERVATION_ORDER = require_external_tool_spec("cancel_agent_reservation_order")
GENERATE_AGENT_ROUTE_GEO = require_external_tool_spec("generate_agent_route_geo")


def get_external_tool_manifest():
    return dict(load_external_tool_manifest())


def get_wanlv_external_tool_manifest():
    return get_external_tool_manifest()
