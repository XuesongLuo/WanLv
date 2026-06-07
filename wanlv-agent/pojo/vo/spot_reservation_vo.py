import json
from typing import Any

from pydantic import BaseModel


class SpotReservationResponseVO(BaseModel):
    """景点预约工具统一返回 VO。"""

    code: int
    msg: str
    data: Any = None

    @classmethod
    def error(cls, msg: str, code: int = 500) -> "SpotReservationResponseVO":
        return cls(code=code, msg=msg, data=None)

    @classmethod
    def error_json(cls, msg: str, code: int = 500) -> str:
        return cls.error(msg=msg, code=code).to_json()

    def to_response_dict(self) -> dict[str, Any]:
        if hasattr(self, "model_dump"):
            return self.model_dump()
        return self.dict()

    def to_json(self) -> str:
        return json.dumps(self.to_response_dict(), ensure_ascii=False)


class SpotReservationBackendResponseVO(BaseModel):
    """后端预约接口返回 VO，保留后端原始结构透传给工具调用方。"""

    response: dict[str, Any]

    @classmethod
    def from_backend(cls, response: dict[str, Any]) -> "SpotReservationBackendResponseVO":
        return cls(response=response)

    @classmethod
    def backend_json(cls, response: dict[str, Any]) -> str:
        return cls.from_backend(response=response).to_json()

    def to_json(self) -> str:
        return json.dumps(self.response, ensure_ascii=False)
