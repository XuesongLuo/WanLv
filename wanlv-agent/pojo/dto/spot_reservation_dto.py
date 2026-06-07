import uuid
from typing import Any
from typing import ClassVar

from pydantic import BaseModel


class SpotReservationBaseDTO(BaseModel):
    """景点预约工具请求 DTO 基类。"""

    backend_method: ClassVar[str]
    backend_path: ClassVar[str]
    use_json_body: ClassVar[bool] = False

    def to_request_dict(self) -> dict[str, Any]:
        """转成后端请求参数，过滤 None，避免把空值传给后端。"""
        if hasattr(self, "model_dump"):
            return self.model_dump(exclude_none=True)
        return self.dict(exclude_none=True)

    def validate_error(self) -> str | None:
        return None

    def to_query_params(self) -> dict[str, Any] | None:
        if self.use_json_body:
            return None
        return self.to_request_dict()

    def to_json_body(self) -> dict[str, Any] | None:
        if not self.use_json_body:
            return None
        return self.to_request_dict()


class SearchReservationSpotsRequestDTO(SpotReservationBaseDTO):
    """搜索可预约景点请求 DTO。"""

    backend_method: ClassVar[str] = "GET"
    backend_path: ClassVar[str] = "/spots/search"

    keyword: str
    scenicAreaId: int | None = None

    @classmethod
    def from_tool_args(cls, keyword: str, scenicAreaId: int | None = None) -> "SearchReservationSpotsRequestDTO":
        return cls(keyword=(keyword or "").strip(), scenicAreaId=scenicAreaId)

    def validate_error(self) -> str | None:
        if not self.keyword:
            return "景点名称关键词不能为空"
        return None


class ListEnabledReservationSpotsRequestDTO(SpotReservationBaseDTO):
    """查询已开启预约景点请求 DTO。"""

    backend_method: ClassVar[str] = "GET"
    backend_path: ClassVar[str] = "/spots/enabled"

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

    backend_method: ClassVar[str] = "GET"
    backend_path: ClassVar[str] = "/slots/match"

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

    def validate_error(self) -> str | None:
        if not self.spotId or not self.visitDate:
            return "景点ID和预约日期不能为空"
        if self.visitorCount <= 0:
            return "预约人数必须大于0"
        return None


class ReservationVisitorDTO(BaseModel):
    """入园人实名信息 DTO。"""

    realName: str
    idCardNo: str
    booker: bool


class CreateAgentReservationOrderRequestDTO(SpotReservationBaseDTO):
    """创建景点预约订单请求 DTO。"""

    backend_method: ClassVar[str] = "POST"
    backend_path: ClassVar[str] = "/orders"
    use_json_body: ClassVar[bool] = True

    userId: int
    slotId: int
    visitorCount: int
    visitors: list[ReservationVisitorDTO] | None = None
    agentSessionCode: str | None = None
    clientRequestId: str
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
        # 真实下单需要幂等ID，未传入时为本次工具调用生成唯一请求号。
        safe_client_request_id = clientRequestId or f"agent-reservation-{uuid.uuid4()}"
        normalized_visitors = cls._normalize_visitors(visitors)
        return cls(
            userId=userId,
            slotId=slotId,
            visitorCount=visitorCount,
            visitors=normalized_visitors,
            agentSessionCode=agentSessionCode,
            clientRequestId=safe_client_request_id,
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

    def validate_error(self) -> str | None:
        if not self.userId or not self.slotId:
            return "用户ID和预约时段ID不能为空"
        if self.visitorCount <= 0:
            return "预约人数必须大于0"
        # 重点：多人预约必须提供每位入园人的实名信息，避免绕过后端防黄牛校验。
        if self.visitorCount > 1 and not self.visitors:
            return "多人预约必须填写每位入园人的身份信息"
        if self.visitors is not None:
            if len(self.visitors) != self.visitorCount:
                return "入园人数量必须与预约人数一致"
            if any(not visitor.realName or not visitor.idCardNo for visitor in self.visitors):
                return "每位入园人的真实姓名和身份证号不能为空"
            if sum(1 for visitor in self.visitors if visitor.booker) != 1:
                return "入园人中必须且只能有一位当前账号本人"
        return None


class ListRecentReservationOrdersRequestDTO(SpotReservationBaseDTO):
    """查询用户近期预约订单请求 DTO。"""

    backend_method: ClassVar[str] = "GET"
    backend_path: ClassVar[str] = "/orders/recent"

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

    def validate_error(self) -> str | None:
        if not self.userId:
            return "用户ID不能为空"
        if self.limit <= 0:
            return "返回数量必须大于0"
        return None


class RecommendReservationSlotsRequestDTO(SpotReservationBaseDTO):
    """推荐可预约时段请求 DTO。"""

    backend_method: ClassVar[str] = "GET"
    backend_path: ClassVar[str] = "/slots/recommend"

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

    def validate_error(self) -> str | None:
        if not self.spotId or not self.startDate:
            return "景点ID和推荐起始日期不能为空"
        if self.days <= 0:
            return "推荐查询天数必须大于0"
        if self.visitorCount <= 0:
            return "预约人数必须大于0"
        if self.limit <= 0:
            return "返回数量必须大于0"
        return None


class CancelAgentReservationOrderRequestDTO(SpotReservationBaseDTO):
    """取消景点预约订单请求 DTO。"""

    backend_method: ClassVar[str] = "POST"
    use_json_body: ClassVar[bool] = True

    reservationNo: str
    userId: int
    cancelReason: str | None = None

    @property
    def backend_path(self) -> str:
        return f"/orders/{self.reservationNo}/cancel"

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

    def validate_error(self) -> str | None:
        if not self.reservationNo:
            return "预约编号不能为空"
        if not self.userId:
            return "用户ID不能为空"
        return None
