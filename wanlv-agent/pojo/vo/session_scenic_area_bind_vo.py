from pydantic import BaseModel


class SessionScenicAreaBindVO(BaseModel):
    code: int = 200
    message: str = "success"
    agent_session_id: int
    session_id: str
    scenic_area_id: int
    scenic_area_source: str | None = None
    scenic_area_confirmed: int = 1
    session_type: str = "SCENIC_SERVICE"
