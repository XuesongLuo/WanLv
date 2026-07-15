from typing import Any

from pydantic import BaseModel


class SessionBindingDTO(BaseModel):
    user_id: int
    binding_type: str
    target_id: int
    target_name: str | None = None
    source: str | None = None
    confirmed: int | None = None
    session_type: str | None = None
    report_date: str | None = None
    session_id: str | None = None
    tenant_id: str | None = None
    app_code: str | None = None
    assistant_code: str | None = None
    channel: str | None = None
    end_user_id: str | None = None
    context_json: dict[str, Any] | None = None
    metadata_json: dict[str, Any] | None = None
