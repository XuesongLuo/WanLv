from pydantic import BaseModel


class HealthCheckResponse(BaseModel):
    service: str
    env: str
    status: str


class ReadyCheckResponse(HealthCheckResponse):
    database_ok: bool
    database_message: str

