from pydantic import BaseModel

from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO


class SessionAnalysisResultVO(BaseModel):
    code: int = 200
    message: str = "success"
    session_id: str
    report_date: str | None = None
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    context_version: int | None = None
    has_snapshot: bool = False
    analysis: AgentSessionAnalysisVO | None = None
