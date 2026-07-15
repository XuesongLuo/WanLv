from __future__ import annotations

import re
from datetime import datetime


_SAFE_SEGMENT_PATTERN = re.compile(r"[^a-zA-Z0-9_-]+")


def resolve_session_code(
    *,
    session_id: str | None,
    user_id: int | None,
    report_date: str | None,
    tenant_id: str | None = None,
    app_code: str | None = None,
    assistant_code: str | None = None,
) -> str:
    raw_session_code = (session_id or "").strip() or _build_default_session_code(user_id=user_id, report_date=report_date)
    scope = build_session_scope(tenant_id=tenant_id, app_code=app_code, assistant_code=assistant_code)
    if not scope or "::" in raw_session_code:
        return raw_session_code
    return f"{scope}::{raw_session_code}"


def build_session_scope(
    *,
    tenant_id: str | None = None,
    app_code: str | None = None,
    assistant_code: str | None = None,
) -> str | None:
    parts: list[str] = []
    if tenant_id:
        parts.append(f"tenant-{_sanitize_segment(tenant_id)}")
    if app_code:
        parts.append(f"app-{_sanitize_segment(app_code)}")
    if assistant_code:
        parts.append(f"assistant-{_sanitize_segment(assistant_code)}")
    return ".".join(parts) or None


def _build_default_session_code(*, user_id: int | None, report_date: str | None) -> str:
    if user_id is None:
        return "session_unknown"
    date_text = report_date or datetime.now().strftime("%Y-%m-%d")
    compact_date = date_text.replace("-", "")
    return f"session_{compact_date}_{user_id}"


def _sanitize_segment(value: str) -> str:
    normalized = _SAFE_SEGMENT_PATTERN.sub("-", str(value).strip()).strip("-_.")
    return (normalized or "default").lower()[:32]
