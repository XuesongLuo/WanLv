from typing import Any
from typing import ClassVar

from agent_service.core.tools.external_tool_manifest import BackendInvocation, ExternalToolSpec, validate_tool_payload
from pydantic import BaseModel


class ExternalToolRequestDTO(BaseModel):
    """Base request model for manifest-driven backend tool invocations."""

    tool_spec: ClassVar[ExternalToolSpec]

    def to_validation_dict(self) -> dict[str, Any]:
        if hasattr(self, "model_dump"):
            return self.model_dump(exclude_none=True)
        return self.dict(exclude_none=True)

    def to_request_dict(self) -> dict[str, Any]:
        return self.to_validation_dict()

    def validate_error(self) -> str | None:
        return validate_tool_payload(self.tool_spec, self.to_validation_dict())

    def to_query_params(self) -> dict[str, Any] | None:
        if self.tool_spec.backend.use_json_body:
            return None
        return self.to_request_dict()

    def to_json_body(self) -> dict[str, Any] | None:
        if not self.tool_spec.backend.use_json_body:
            return None
        return self.to_request_dict()

    def get_backend_path(self) -> str:
        return self.tool_spec.backend.path

    def to_backend_invocation(self) -> BackendInvocation:
        return BackendInvocation(
            method=self.tool_spec.backend.method,
            path=self.get_backend_path(),
            params=self.to_query_params(),
            json_body=self.to_json_body(),
            operation_name=self.tool_spec.name,
        )
