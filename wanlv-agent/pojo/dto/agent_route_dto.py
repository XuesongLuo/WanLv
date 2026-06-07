from typing import Any
from typing import ClassVar

from pydantic import BaseModel


class AgentRouteBaseDTO(BaseModel):
    """Agent 路线工具请求 DTO 基类。"""

    backend_method: ClassVar[str]
    backend_path: ClassVar[str]
    use_json_body: ClassVar[bool] = True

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


class GenerateAgentRouteGeoRequestDTO(AgentRouteBaseDTO):
    """生成 Agent 定制路线轨迹请求 DTO。"""

    backend_method: ClassVar[str] = "POST"
    backend_path: ClassVar[str] = "/routes/geo/generate"

    userId: int
    scenicName: str
    routeName: str | None = None
    spotNames: list[str]
    roadTypes: list[str] | None = None
    snapToleranceMeters: int | float | None = None
    fallbackStrategy: str | None = None

    @classmethod
    def from_tool_args(
            cls,
            userId: int,
            scenicName: str,
            spotNames: list[str],
            routeName: str | None = None,
            roadTypes: list[str] | None = None,
            snapToleranceMeters: int | float | None = None,
            fallbackStrategy: str | None = None,
    ) -> "GenerateAgentRouteGeoRequestDTO":
        normalized_spot_names = [
            str(spot_name).strip()
            for spot_name in (spotNames or [])
            if str(spot_name).strip()
        ]
        normalized_road_types = cls._normalize_string_list(roadTypes)
        safe_fallback_strategy = (fallbackStrategy or "").strip().upper() or None

        return cls(
            userId=userId,
            scenicName=(scenicName or "").strip(),
            routeName=(routeName or "").strip() or None,
            spotNames=normalized_spot_names,
            roadTypes=normalized_road_types,
            snapToleranceMeters=snapToleranceMeters,
            fallbackStrategy=safe_fallback_strategy,
        )

    @staticmethod
    def _normalize_string_list(values: list[str] | None) -> list[str] | None:
        if values is None:
            return None

        normalized_values = [
            str(value).strip()
            for value in values
            if str(value).strip()
        ]
        return normalized_values or None

    def validate_error(self) -> str | None:
        if not self.userId:
            return "用户ID不能为空"
        if not self.scenicName:
            return "景区名称不能为空"
        # 重点：后端按 Agent 给出的景点顺序生成路线，至少要有两个有效景点才能成线。
        if len(self.spotNames) < 2:
            return "定制路线至少需要2个有效景点"
        if self.snapToleranceMeters is not None and self.snapToleranceMeters <= 0:
            return "景点吸附容忍距离必须大于0"
        if self.fallbackStrategy and self.fallbackStrategy not in {"DIRECT_SEGMENT", "FAIL"}:
            return "兜底策略只能是DIRECT_SEGMENT或FAIL"
        return None
