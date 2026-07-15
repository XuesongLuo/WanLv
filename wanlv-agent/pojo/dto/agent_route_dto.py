from typing import Any
from typing import ClassVar

from agent_service.adapters.wanlv.manifests.tool_manifest import GENERATE_AGENT_ROUTE_GEO
from agent_service.core.tools.external_request import ExternalToolRequestDTO
from agent_service.core.tools.external_tool_manifest import ExternalToolSpec


class AgentRouteBaseDTO(ExternalToolRequestDTO):
    """Agent 路线工具请求 DTO 基类。"""

    tool_spec: ClassVar[ExternalToolSpec]


class GenerateAgentRouteGeoRequestDTO(AgentRouteBaseDTO):
    """生成 Agent 定制路线轨迹请求 DTO。"""

    tool_spec: ClassVar[ExternalToolSpec] = GENERATE_AGENT_ROUTE_GEO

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
