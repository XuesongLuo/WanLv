from pydantic import BaseModel


class AgentChatResponseVO(BaseModel):
    """问答接口响应 VO。"""

    code: int = 200
    message: str = "请求成功"
    session_id: str
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    response: str
    detected_scenic_area_id: int | None = None
    detected_scenic_area_name: str | None = None
    detection_confidence: float | None = None
    need_scenic_area_confirm: bool = False
    session_type_suggestion: str = "CONSULTATION"
