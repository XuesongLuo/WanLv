from typing import Any

from pydantic import BaseModel

from pojo.dto.analysis_message_dto import AnalysisMessageDTO


class AgentSessionAnalysisRequestDTO(BaseModel):
    """会话分析接口请求 DTO。"""

    user_id: int
    report_date: str
    session_id: str
    scenic_area_id: int | None = None
    session_type: str = "CONSULTATION"
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    context_json: dict[str, Any] | None = None
    metadata_json: dict[str, Any] | None = None
    messages: list[AnalysisMessageDTO]
