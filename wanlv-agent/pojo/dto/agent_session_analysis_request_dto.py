from pydantic import BaseModel

from pojo.dto.analysis_message_dto import AnalysisMessageDTO


class AgentSessionAnalysisRequestDTO(BaseModel):
    """会话分析接口请求 DTO。"""

    user_id: int
    report_date: str
    session_id: str
    scenic_area_id: int | None = None
    session_type: str = "CONSULTATION"
    messages: list[AnalysisMessageDTO]
