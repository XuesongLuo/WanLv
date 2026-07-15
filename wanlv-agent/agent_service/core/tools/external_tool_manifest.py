from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BackendInvocation:
    method: str
    path: str
    params: dict[str, Any] | None = None
    json_body: dict[str, Any] | None = None
    operation_name: str | None = None


@dataclass(frozen=True)
class BackendInvocationSpec:
    method: str
    path: str
    use_json_body: bool = False


@dataclass(frozen=True)
class ExternalToolSpec:
    name: str
    description: str
    backend: BackendInvocationSpec
    parameter_schema: dict[str, Any]


def validate_tool_payload(spec: ExternalToolSpec, payload: dict[str, Any]) -> str | None:
    for field_name, field_schema in spec.parameter_schema.items():
        value = payload.get(field_name)
        if _is_required(field_schema, payload) and _is_empty(value):
            return _message(field_schema, "required_message", f"{field_name} is required")
        if _is_empty(value):
            continue

        min_value = field_schema.get("min")
        if min_value is not None and _is_number(value) and value < min_value:
            return _message(field_schema, "min_message", f"{field_name} must be greater than or equal to {min_value}")

        enum_values = field_schema.get("enum")
        if enum_values and value not in enum_values:
            return _message(field_schema, "enum_message", f"{field_name} must be one of {enum_values}")

        min_items = field_schema.get("minItems")
        if min_items is not None and _has_length(value) and len(value) < min_items:
            return _message(field_schema, "min_items_message", f"{field_name} must contain at least {min_items} items")

        length_equals_field = field_schema.get("lengthEqualsField")
        if length_equals_field and _has_length(value):
            expected_length = payload.get(length_equals_field)
            if expected_length is not None and len(value) != expected_length:
                return _message(field_schema, "length_equals_message", f"{field_name} length must equal {length_equals_field}")

        item_required_fields = field_schema.get("itemRequiredFields") or []
        if item_required_fields and isinstance(value, list):
            for item in value:
                item_data = _to_dict(item)
                if any(_is_empty(item_data.get(item_field)) for item_field in item_required_fields):
                    return _message(field_schema, "item_required_message", f"{field_name} item fields are required")

        exactly_one_item_true_field = field_schema.get("exactlyOneItemTrueField")
        if exactly_one_item_true_field and isinstance(value, list):
            true_count = sum(1 for item in value if bool(_to_dict(item).get(exactly_one_item_true_field)))
            if true_count != 1:
                return _message(
                    field_schema,
                    "exactly_one_item_true_message",
                    f"{field_name} must contain exactly one item with {exactly_one_item_true_field}=true",
                )
    return None


def _is_required(field_schema: dict[str, Any], payload: dict[str, Any]) -> bool:
    required_when = field_schema.get("requiredWhen")
    if required_when:
        other_value = payload.get(required_when.get("field"))
        if "gt" in required_when and _is_number(other_value):
            return other_value > required_when["gt"]
    return bool(field_schema.get("required"))


def _is_empty(value: Any) -> bool:
    return value is None or value == "" or value == []


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _has_length(value: Any) -> bool:
    return isinstance(value, list | tuple | str)


def _to_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    return {}


def _message(field_schema: dict[str, Any], key: str, fallback: str) -> str:
    return str(field_schema.get(key) or fallback)
