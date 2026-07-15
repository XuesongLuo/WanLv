from pydantic import BaseModel


class SessionAnalysisTriggerDTO(BaseModel):
    user_id: int | None = None
    report_date: str | None = None
    session_id: str | None = None
    force_reanalyze: bool = False
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
