from pydantic import BaseModel


class ScenicAreaDetection(BaseModel):
    """景区候选识别结果，仅用于建议，不代表最终业务绑定。"""

    scenic_area_id: int | None = None
    scenic_area_name: str | None = None
    detection_confidence: float | None = None
    need_scenic_area_confirm: bool = False
    session_type_suggestion: str = "CONSULTATION"
