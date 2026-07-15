from __future__ import annotations

import json
from typing import Any, Protocol

from utils.http_request_tool import HttpRequestError
from utils.logger_handler import logger


class BackendInvocationProtocol(Protocol):
    method: str
    path: str
    params: dict[str, Any] | None
    json_body: dict[str, Any] | None
    operation_name: str | None


class BackendRequestDTOProtocol(Protocol):
    def validate_error(self) -> str | None: ...

    def to_backend_invocation(self) -> BackendInvocationProtocol: ...


class ExternalBackendClientProtocol(Protocol):
    def request_invocation(self, invocation: BackendInvocationProtocol) -> dict[str, Any]: ...


class ExternalToolInvoker:
    def __init__(self, *, client: ExternalBackendClientProtocol, domain: str) -> None:
        self.client = client
        self.domain = domain

    def invoke(self, request_dto: BackendRequestDTOProtocol) -> str:
        validation_error = request_dto.validate_error()
        if validation_error:
            return self._error_response(validation_error, code=400)

        invocation = request_dto.to_backend_invocation()
        try:
            response = self.client.request_invocation(invocation)
            return json.dumps(response, ensure_ascii=False)
        except HttpRequestError as exc:
            logger.error("[external tool] domain=%s operation=%s failed: %s", self.domain, invocation.operation_name, exc)
            return self._error_response(str(exc), code=500)

    def _error_response(self, msg: str, *, code: int) -> str:
        return json.dumps({"code": code, "msg": msg, "data": None}, ensure_ascii=False)
