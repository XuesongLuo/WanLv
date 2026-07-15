from pydantic import BaseModel


class SessionBindingVO(BaseModel):
    code: int = 200
    message: str = "success"
    agent_session_id: int
    session_id: str
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    binding_type: str
    target_id: int
    target_name: str | None = None
    source: str | None = None
    confirmed: int = 1
    session_type: str = "BOUND_CONTEXT"
