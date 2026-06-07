from pydantic import BaseModel


class SessionScenicAreaBindDTO(BaseModel):
    user_id: int
    scenic_area_id: int
    scenic_area_source: str | None = None
    scenic_area_confirmed: int | None = None
    session_type: str | None = None
    report_date: str | None = None
    session_id: str | None = None
