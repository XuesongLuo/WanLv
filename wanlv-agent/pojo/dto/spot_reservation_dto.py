from typing import Any
from typing import ClassVar

from agent_service.adapters.wanlv.manifests.tool_manifest import (
    CANCEL_AGENT_RESERVATION_ORDER,
    CREATE_AGENT_RESERVATION_ORDER,
    LIST_ENABLED_RESERVATION_SPOTS,
    LIST_RECENT_RESERVATION_ORDERS,
    MATCH_RESERVATION_SLOT,
    RECOMMEND_RESERVATION_SLOTS,
    SEARCH_RESERVATION_SPOTS,
)
from agent_service.core.tools.external_request import ExternalToolRequestDTO
from agent_service.core.tools.external_tool_manifest import ExternalToolSpec
from pydantic import BaseModel


class SpotReservationBaseDTO(ExternalToolRequestDTO):
    """景点预约工具请求 DTO 基类。"""

    tool_spec: ClassVar[ExternalToolSpec]


class SearchReservationSpotsRequestDTO(SpotReservationBaseDTO):
    """搜索可预约景点请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = SEARCH_RESERVATION_SPOTS

    keyword: str
    scenicAreaId: int | None = None

    @classmethod
    def from_tool_args(cls, keyword: str, scenicAreaId: int | None = None) -> "SearchReservationSpotsRequestDTO":
        return cls(keyword=(keyword or "").strip(), scenicAreaId=scenicAreaId)

class ListEnabledReservationSpotsRequestDTO(SpotReservationBaseDTO):
    """查询已开启预约景点请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = LIST_ENABLED_RESERVATION_SPOTS

    scenicAreaId: int | None = None
    keyword: str | None = None

    @classmethod
    def from_tool_args(
            cls,
            scenicAreaId: int | None = None,
            keyword: str | None = None,
    ) -> "ListEnabledReservationSpotsRequestDTO":
        safe_keyword = (keyword or "").strip() or None
        return cls(scenicAreaId=scenicAreaId, keyword=safe_keyword)


class MatchReservationSlotRequestDTO(SpotReservationBaseDTO):
    """匹配可预约时段请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = MATCH_RESERVATION_SLOT

    spotId: int
    visitDate: str
    targetTime: str | None = None
    visitorCount: int = 1

    @classmethod
    def from_tool_args(
            cls,
            spotId: int,
            visitDate: str,
            targetTime: str | None = None,
            visitorCount: int = 1,
    ) -> "MatchReservationSlotRequestDTO":
        return cls(
            spotId=spotId,
            visitDate=visitDate,
            targetTime=targetTime,
            visitorCount=visitorCount,
        )

class ReservationVisitorDTO(BaseModel):
    """入园人实名信息 DTO。"""

    realName: str
    idCardNo: str
    booker: bool


class CreateAgentReservationOrderRequestDTO(SpotReservationBaseDTO):
    """创建景点预约订单请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = CREATE_AGENT_RESERVATION_ORDER

    userId: int
    slotId: int
    visitorCount: int
    visitors: list[ReservationVisitorDTO] | None = None
    agentSessionCode: str | None = None
    clientRequestId: str | None = None
    remark: str | None = None

    @classmethod
    def from_tool_args(
            cls,
            userId: int,
            slotId: int,
            visitorCount: int,
            visitors: list[dict[str, Any]] | None = None,
            agentSessionCode: str | None = None,
            clientRequestId: str | None = None,
            remark: str | None = None,
    ) -> "CreateAgentReservationOrderRequestDTO":
        normalized_visitors = cls._normalize_visitors(visitors)
        return cls(
            userId=userId,
            slotId=slotId,
            visitorCount=visitorCount,
            visitors=normalized_visitors,
            agentSessionCode=agentSessionCode,
            clientRequestId=(clientRequestId or "").strip() or None,
            remark=remark,
        )

    @staticmethod
    def _normalize_visitors(visitors: list[dict[str, Any]] | None) -> list[ReservationVisitorDTO] | None:
        if visitors is None:
            return None

        normalized_visitors: list[ReservationVisitorDTO] = []
        for visitor in visitors:
            normalized_visitors.append(
                ReservationVisitorDTO(
                    realName=str(visitor.get("realName") or "").strip(),
                    idCardNo=str(visitor.get("idCardNo") or "").strip(),
                    booker=CreateAgentReservationOrderRequestDTO._normalize_bool(visitor.get("booker")),
                )
            )
        return normalized_visitors

    @staticmethod
    def _normalize_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"true", "1", "yes", "y"}
        return bool(value)

class ListRecentReservationOrdersRequestDTO(SpotReservationBaseDTO):
    """查询用户近期预约订单请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = LIST_RECENT_RESERVATION_ORDERS

    userId: int
    status: str | None = None
    limit: int = 5

    @classmethod
    def from_tool_args(
            cls,
            userId: int,
            status: str | None = None,
            limit: int = 5,
    ) -> "ListRecentReservationOrdersRequestDTO":
        return cls(userId=userId, status=status, limit=limit)

class RecommendReservationSlotsRequestDTO(SpotReservationBaseDTO):
    """推荐可预约时段请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = RECOMMEND_RESERVATION_SLOTS

    spotId: int
    startDate: str
    days: int = 7
    targetTime: str | None = None
    visitorCount: int = 1
    limit: int = 5

    @classmethod
    def from_tool_args(
            cls,
            spotId: int,
            startDate: str,
            days: int = 7,
            targetTime: str | None = None,
            visitorCount: int = 1,
            limit: int = 5,
    ) -> "RecommendReservationSlotsRequestDTO":
        return cls(
            spotId=spotId,
            startDate=startDate,
            days=days,
            targetTime=targetTime,
            visitorCount=visitorCount,
            limit=limit,
        )

class CancelAgentReservationOrderRequestDTO(SpotReservationBaseDTO):
    """取消景点预约订单请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = CANCEL_AGENT_RESERVATION_ORDER

    reservationNo: str
    userId: int
    cancelReason: str | None = None

    def get_backend_path(self) -> str:
        return self.tool_spec.backend.path.format(reservationNo=self.reservationNo)

    @classmethod
    def from_tool_args(
            cls,
            reservationNo: str,
            userId: int,
            cancelReason: str | None = None,
    ) -> "CancelAgentReservationOrderRequestDTO":
        return cls(
            reservationNo=(reservationNo or "").strip(),
            userId=userId,
            cancelReason=cancelReason,
        )

    def to_request_dict(self) -> dict[str, Any]:
        data = super().to_request_dict()
        data.pop("reservationNo", None)
        return data
