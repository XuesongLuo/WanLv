from pydantic import BaseModel

from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO


class SessionAnalysisResultVO(BaseModel):
    code: int = 200
    message: str = "success"
    session_id: str
    report_date: str | None = None
    context_version: int | None = None
    has_snapshot: bool = False
    analysis: AgentSessionAnalysisVO | None = None
