from typing import Any

from pydantic import BaseModel


class AgentChatRequestDTO(BaseModel):
    """问答接口请求 DTO。"""

    query: str
    session_id: str
    user_name: str
    user_id: int
    report_date: str | None = None
    scenic_area_id: int | None = None
    scenic_area_name: str | None = None
    user_nickname: str | None = None
    age: int | None = None
    gender: str | None = None
    message_type: str = "text"
    voice_text: str | None = None
    user_profile: dict[str, Any] | None = None
