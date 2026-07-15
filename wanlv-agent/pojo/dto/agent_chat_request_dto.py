from typing import Any

from pydantic import BaseModel


class AgentChatRequestDTO(BaseModel):
    """问答接口请求 DTO。"""

    query: str
    session_id: str | None = None
    user_name: str
    user_id: int
    report_date: str | None = None
    scenic_area_id: int | None = None
    scenic_area_name: str | None = None
    detection_confidence: float | None = None
    need_scenic_area_confirm: bool = False
    session_type_suggestion: str = "CONSULTATION"
    user_nickname: str | None = None
    age: int | None = None
    gender: str | None = None
    message_type: str = "text"
    voice_text: str | None = None
    user_profile: dict[str, Any] | None = None
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    context_json: dict[str, Any] | None = None
    metadata_json: dict[str, Any] | None = None
