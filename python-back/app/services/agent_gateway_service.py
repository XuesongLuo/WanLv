from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings
from app.core.exceptions import AppException
from app.domain.report.schemas import (
    AgentChatRequest,
    AgentChatVO,
    SessionBindingRequest,
    SessionBindingVO,
)
from app.services.agent_context_service import AgentContextService
from sqlalchemy.orm import Session


class AgentGatewayService:
    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def chat(self, payload: AgentChatRequest) -> AgentChatVO:
        context = AgentContextService(self.db).resolve_chat_context(payload) if self.db is not None else {}
        response = self._post_agent_json("/chat", self._build_chat_body(payload, context))
        if int(response.get("code") or 200) != 200:
            raise AppException(
                str(response.get("message") or response.get("msg") or "Agent 问答失败"),
                code=int(response.get("code") or 500),
                details={"agentResponse": response},
            )
        return self._normalize_chat_response(response, fallback=payload, resolved_context=context)

    def bind_session(self, payload: SessionBindingRequest) -> SessionBindingVO:
        response = self._post_agent_json("/session/bind", self._build_session_bind_body(payload))
        if int(response.get("code") or 200) != 200:
            raise AppException(
                str(response.get("message") or response.get("msg") or "Agent 会话绑定失败"),
                code=int(response.get("code") or 500),
                details={"agentResponse": response},
            )
        return self._normalize_session_bind_response(response, fallback=payload)

    def _post_agent_json(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{settings.wanlv_agent_base_url.rstrip('/')}{path}"
        timeout = max(settings.wanlv_agent_read_timeout_ms / 1000, 1)
        request = Request(
            url,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                raw_body = response.read().decode("utf-8")
        except HTTPError as exc:
            raw_body = exc.read().decode("utf-8", errors="replace")
            raise AppException(f"Agent 服务调用失败: HTTP {exc.code}", details={"body": raw_body})
        except URLError as exc:
            raise AppException(f"调用 Agent 服务失败: {exc.reason}")
        except TimeoutError:
            raise AppException("Agent 服务响应超时，请稍后重试")

        if not raw_body.strip():
            raise AppException("Agent 服务返回为空")
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise AppException("Agent 服务响应解析失败", details={"error": str(exc)})
        if not isinstance(parsed, dict):
            raise AppException("Agent 服务响应格式不正确")
        return parsed

    def _build_chat_body(self, payload: AgentChatRequest, resolved_context: dict[str, Any] | None = None) -> dict[str, Any]:
        resolved_context = resolved_context or {}
        context_json = dict(payload.contextJson or {})
        context_json["tourism"] = resolved_context
        return {
            "query": payload.query,
            "session_id": payload.sessionId,
            "user_name": payload.userName or f"用户{payload.userId}",
            "user_id": payload.userId,
            "report_date": payload.reportDate,
            "scenic_area_id": resolved_context.get("scenic_area_id", payload.scenicAreaId),
            "scenic_area_name": resolved_context.get("scenic_area_name", payload.scenicAreaName),
            "detection_confidence": resolved_context.get("detection_confidence"),
            "need_scenic_area_confirm": resolved_context.get("need_scenic_area_confirm", False),
            "session_type_suggestion": resolved_context.get("session_type", "CONSULTATION"),
            "user_nickname": payload.userNickname,
            "age": payload.age,
            "gender": payload.gender,
            "message_type": payload.messageType,
            "voice_text": payload.voiceText,
            "user_profile": payload.userProfile,
            "tenant_id": payload.tenantId or settings.wanlv_agent_default_tenant_id,
            "app_code": payload.appCode or settings.wanlv_agent_default_app_code,
            "assistant_code": payload.assistantCode or settings.wanlv_agent_default_assistant_code,
            "channel": payload.channel or settings.wanlv_agent_default_channel,
            "end_user_id": payload.endUserId,
            "context_json": context_json,
            "metadata_json": payload.metadataJson,
        }

    def _build_session_bind_body(self, payload: SessionBindingRequest) -> dict[str, Any]:
        return {
            "user_id": payload.userId,
            "binding_type": payload.bindingType,
            "target_id": payload.targetId,
            "target_name": payload.targetName,
            "source": payload.source,
            "confirmed": payload.confirmed,
            "session_type": payload.sessionType,
            "report_date": payload.reportDate,
            "session_id": payload.sessionId,
            "tenant_id": payload.tenantId or settings.wanlv_agent_default_tenant_id,
            "app_code": payload.appCode or settings.wanlv_agent_default_app_code,
            "assistant_code": payload.assistantCode or settings.wanlv_agent_default_assistant_code,
            "channel": payload.channel or settings.wanlv_agent_default_channel,
            "end_user_id": payload.endUserId,
            "context_json": payload.contextJson,
            "metadata_json": payload.metadataJson,
        }

    def _normalize_chat_response(self, response: dict[str, Any], *, fallback: AgentChatRequest, resolved_context: dict[str, Any] | None = None) -> AgentChatVO:
        resolved_context = resolved_context or {}
        answer = str(response.get("response") or response.get("answer") or "")
        detected_scenic_area_id = resolved_context.get("scenic_area_id") or response.get("detected_scenic_area_id") or response.get("detectedScenicAreaId")
        detected_scenic_area_name = resolved_context.get("scenic_area_name") or response.get("detected_scenic_area_name") or response.get("detectedScenicAreaName")
        return AgentChatVO(
            sessionId=str(response.get("session_id") or response.get("sessionId") or fallback.sessionId or ""),
            answer=answer,
            response=answer,
            tenantId=response.get("tenant_id") or response.get("tenantId") or fallback.tenantId,
            appCode=response.get("app_code") or response.get("appCode") or fallback.appCode,
            assistantCode=response.get("assistant_code") or response.get("assistantCode") or fallback.assistantCode,
            channel=response.get("channel") or fallback.channel,
            endUserId=response.get("end_user_id") or response.get("endUserId") or fallback.endUserId,
            detectedScenicAreaId=detected_scenic_area_id,
            detectedScenicAreaName=detected_scenic_area_name,
            detectionConfidence=resolved_context.get("detection_confidence") or response.get("detection_confidence") or response.get("detectionConfidence"),
            needScenicAreaConfirm=bool(
                response.get("need_scenic_area_confirm")
                if "need_scenic_area_confirm" in response
                else response.get("needScenicAreaConfirm", False)
            ),
            sessionTypeSuggestion=(
                response.get("session_type_suggestion")
                or response.get("sessionTypeSuggestion")
                or "CONSULTATION"
            ),
            scenicAreaId=fallback.scenicAreaId or detected_scenic_area_id,
            scenicAreaName=fallback.scenicAreaName or detected_scenic_area_name,
        )

    def _normalize_session_bind_response(
        self,
        response: dict[str, Any],
        *,
        fallback: SessionBindingRequest,
    ) -> SessionBindingVO:
        return SessionBindingVO(
            agentSessionId=response.get("agent_session_id") or response.get("agentSessionId"),
            sessionId=str(response.get("session_id") or response.get("sessionId") or fallback.sessionId or ""),
            tenantId=response.get("tenant_id") or response.get("tenantId") or fallback.tenantId,
            appCode=response.get("app_code") or response.get("appCode") or fallback.appCode,
            assistantCode=response.get("assistant_code") or response.get("assistantCode") or fallback.assistantCode,
            channel=response.get("channel") or fallback.channel,
            endUserId=response.get("end_user_id") or response.get("endUserId") or fallback.endUserId,
            bindingType=response.get("binding_type") or response.get("bindingType") or fallback.bindingType,
            targetId=int(response.get("target_id") or response.get("targetId") or fallback.targetId),
            targetName=response.get("target_name") or response.get("targetName") or fallback.targetName,
            source=response.get("source") or fallback.source,
            confirmed=int(response.get("confirmed") or fallback.confirmed or 1),
            sessionType=response.get("session_type") or response.get("sessionType") or fallback.sessionType or "BOUND_CONTEXT",
        )
