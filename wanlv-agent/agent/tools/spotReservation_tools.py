"""
景点预约工具
"""
from typing import Any

from langchain_core.tools import tool

from pojo.dto.spot_reservation_dto import (
    CancelAgentReservationOrderRequestDTO,
    CreateAgentReservationOrderRequestDTO,
    ListEnabledReservationSpotsRequestDTO,
    ListRecentReservationOrdersRequestDTO,
    MatchReservationSlotRequestDTO,
    RecommendReservationSlotsRequestDTO,
    SpotReservationBaseDTO,
    SearchReservationSpotsRequestDTO,
)
from pojo.vo.spot_reservation_vo import (
    SpotReservationBackendResponseVO,
    SpotReservationResponseVO,
)
from utils.http_request_tool import HttpRequestError, request_json
from utils.config_handler import agent_conf
from utils.logger_handler import logger


def _get_reservation_config() -> dict[str, Any]:
    backend_conf = agent_conf.get("backend", {})
    api_prefix_conf = agent_conf.get("backend_api_prefix", {})
    reservation_conf = agent_conf.get("reservation_backend", {})
    base_url = backend_conf.get("base_url") or reservation_conf.get("base_url", "http://127.0.0.1:8080")
    api_prefix = api_prefix_conf.get("reservation") or reservation_conf.get("api_prefix", "/reservation/agent")
    timeout = backend_conf.get("timeout") or reservation_conf.get("timeout", 10)

    return {
        "base_url": base_url,
        "api_prefix": api_prefix.rstrip("/"),
        "timeout": timeout,
    }


def _tool_response(response: dict[str, Any]) -> str:
    return SpotReservationBackendResponseVO.backend_json(response)


def _error_response(msg: str, code: int = 500) -> str:
    # 统一错误返回封装，避免工具内到处散落返回 dict。
    return SpotReservationResponseVO.error_json(msg=msg, code=code)


def _call_reservation_backend(request_dto: SpotReservationBaseDTO) -> str:
    validation_error = request_dto.validate_error()
    if validation_error:
        return _error_response(validation_error)

    conf = _get_reservation_config()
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
        logger.error(f"[spot reservation] 调用后端预约接口失败: {e}")
        return _error_response(str(e))


@tool(description="仅用于预约、可预约查询、预约时段匹配前的景点定位：根据景点名称关键词搜索可预约景点。普通景点介绍、开放时间、演出信息、路线咨询不要调用本工具，应使用rag_summarize。keyword必填，scenicAreaId可选。返回结果包含matchType和confidence，可用于判断匹配可信度。")
def search_reservation_spots(keyword: str, scenicAreaId: int | None = None) -> str:
    request_dto = SearchReservationSpotsRequestDTO.from_tool_args(keyword, scenicAreaId)
    return _call_reservation_backend(request_dto)


@tool(description="仅用于预约、可预约查询、预约下单前的候选景点枚举：查询已开启预约的景点列表。普通景点介绍、开放时间、演出信息、路线咨询不要调用本工具，应使用rag_summarize。scenicAreaId可选，不传则查询所有景区下已开启预约的景点；keyword可选，用于按景点名称进一步过滤。当用户只说明景区、没有明确景点名称时优先调用。返回后端JSON字符串。")
def list_enabled_reservation_spots(
        scenicAreaId: int | None = None,
        keyword: str | None = None,
) -> str:
    request_dto = ListEnabledReservationSpotsRequestDTO.from_tool_args(
        scenicAreaId=scenicAreaId,
        keyword=keyword,
    )
    return _call_reservation_backend(request_dto)


@tool(description="查询指定日期和目标时间附近的可预约时段。spotId为景点ID，visitDate格式yyyy-MM-dd，targetTime格式HH:mm:ss可选，visitorCount为预约人数默认1。返回后端JSON字符串。")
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


@tool(description="创建景点预约订单。userId、slotId、visitorCount必填；slotId必须来自match_reservation_slot返回的matchedSlot.slotId；只预约本人1人时visitors可不传，后端自动使用当前账号实名信息；多人预约时visitors必填，每项包含realName、idCardNo、booker且只能一位booker=true；agentSessionCode、clientRequestId、remark可选。返回后端JSON字符串。")
def create_agent_reservation_order(
        userId: int,
        slotId: int,
        visitorCount: int,
        visitors: list[dict[str, Any]] | None = None,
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


@tool(description="查询当前用户近期预约订单。userId必填；status可选；limit默认5。用于查看已有预约或取消预约前定位订单。")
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


@tool(description="推荐可预约时段。spotId和startDate必填；days、targetTime、visitorCount、limit可选。常用于匹配不到可用时段时给用户备选方案。")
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


@tool(description="取消景点预约订单。reservationNo和userId必填；cancelReason可选。没有预约编号时应先查询近期预约并让用户确认。")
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
