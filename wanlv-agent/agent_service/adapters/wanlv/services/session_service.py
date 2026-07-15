from __future__ import annotations

import json
from datetime import datetime

from agent_service.core.session import resolve_session_code
from agent_service.repositories.mysql import AgentChatStore
from pojo.dto.agent_session_analysis_request_dto import AgentSessionAnalysisRequestDTO
from pojo.dto.analysis_message_dto import AnalysisMessageDTO
from pojo.dto.session_analysis_trigger_dto import SessionAnalysisTriggerDTO
from pojo.dto.session_binding_dto import SessionBindingDTO
from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO
from pojo.vo.session_analysis_result_vo import SessionAnalysisResultVO
from pojo.vo.session_binding_vo import SessionBindingVO
from service.session_analysis_service import build_session_analysis
from utils.logger_handler import logger


def trigger_session_analysis(trigger: SessionAnalysisTriggerDTO) -> SessionAnalysisResultVO:
    store = AgentChatStore()
    session = _resolve_session(
        store,
        trigger.user_id,
        trigger.report_date,
        trigger.session_id,
        trigger.tenant_id,
        trigger.app_code,
        trigger.assistant_code,
    )
    if session is None:
        return SessionAnalysisResultVO(
            code=404,
            message="session not found",
            session_id=_resolve_requested_session_code(trigger),
            report_date=trigger.report_date,
            tenant_id=trigger.tenant_id,
            app_code=trigger.app_code,
            assistant_code=trigger.assistant_code,
            has_snapshot=False,
            analysis=None,
        )

    latest_snapshot = store.get_latest_context_snapshot(session["session_code"])
    if latest_snapshot and not trigger.force_reanalyze:
        analysis = _analysis_from_snapshot(latest_snapshot)
        if analysis is not None:
            return SessionAnalysisResultVO(
                session_id=session["session_code"],
                report_date=str(session.get("report_date")) if session.get("report_date") else None,
                tenant_id=session.get("tenant_id"),
                app_code=session.get("app_code"),
                assistant_code=session.get("assistant_code"),
                channel=session.get("channel"),
                end_user_id=session.get("end_user_id"),
                context_version=latest_snapshot.get("context_version"),
                has_snapshot=True,
                analysis=analysis,
            )

    messages = store.list_visible_messages(session["id"])
    if not messages:
        return SessionAnalysisResultVO(
            code=400,
            message="session has no visible messages",
            session_id=session["session_code"],
            report_date=str(session.get("report_date")) if session.get("report_date") else None,
            tenant_id=session.get("tenant_id"),
            app_code=session.get("app_code"),
            assistant_code=session.get("assistant_code"),
            channel=session.get("channel"),
            end_user_id=session.get("end_user_id"),
            has_snapshot=False,
            analysis=None,
        )

    request = AgentSessionAnalysisRequestDTO(
        user_id=session["user_id"],
        report_date=str(session.get("report_date") or ""),
        session_id=session["session_code"],
        scenic_area_id=session.get("scenic_area_id"),
        session_type=session.get("session_type") or "CONSULTATION",
        tenant_id=session.get("tenant_id"),
        app_code=session.get("app_code"),
        assistant_code=session.get("assistant_code"),
        channel=session.get("channel"),
        end_user_id=session.get("end_user_id"),
        context_json=store._json_loads(session.get("context_json"), None),
        metadata_json=store._json_loads(session.get("metadata_json"), None),
        messages=[
            AnalysisMessageDTO(role=message["role"], content=message.get("content") or "")
            for message in messages
        ],
    )
    analysis = build_session_analysis(request)
    profile_signal = {
        "interest_tags": analysis.interest_tags,
        "focus_topics": analysis.focus_topics,
        "service_needs": analysis.service_suggestions,
        "knowledge_gaps": analysis.knowledge_gap_points,
        "sentiment_label": analysis.overall_sentiment,
        "sentiment_score": analysis.sentiment_score,
    }
    structured_memory = {
        "summary": analysis.summary,
        "focus_topics": analysis.focus_topics,
        "service_suggestions": analysis.service_suggestions,
        "knowledge_gap_points": analysis.knowledge_gap_points,
    }
    context_version = store.save_context_snapshot(
        session_id=session["id"],
        session_code=session["session_code"],
        user_id=session["user_id"],
        summary_text=analysis.summary,
        structured_memory=structured_memory,
        profile_signal=profile_signal,
        source_message_to=len(messages),
    )
    store.save_profile_snapshot_and_merge(
        session_id=session["id"],
        session_code=session["session_code"],
        user_id=session["user_id"],
        summary_text=analysis.summary,
        profile_signal=profile_signal,
    )
    logger.info(
        "[session analysis trigger] session_id=%s context_version=%s force=%s",
        session["session_code"],
        context_version,
        trigger.force_reanalyze,
    )
    return SessionAnalysisResultVO(
        session_id=session["session_code"],
        report_date=str(session.get("report_date")) if session.get("report_date") else None,
        tenant_id=session.get("tenant_id"),
        app_code=session.get("app_code"),
        assistant_code=session.get("assistant_code"),
        channel=session.get("channel"),
        end_user_id=session.get("end_user_id"),
        context_version=context_version,
        has_snapshot=True,
        analysis=analysis,
    )


def query_session_analysis(trigger: SessionAnalysisTriggerDTO) -> SessionAnalysisResultVO:
    store = AgentChatStore()
    session = _resolve_session(
        store,
        trigger.user_id,
        trigger.report_date,
        trigger.session_id,
        trigger.tenant_id,
        trigger.app_code,
        trigger.assistant_code,
    )
    if session is None:
        return SessionAnalysisResultVO(
            code=404,
            message="session not found",
            session_id=_resolve_requested_session_code(trigger),
            report_date=trigger.report_date,
            tenant_id=trigger.tenant_id,
            app_code=trigger.app_code,
            assistant_code=trigger.assistant_code,
            has_snapshot=False,
            analysis=None,
        )

    latest_snapshot = store.get_latest_context_snapshot(session["session_code"])
    if latest_snapshot is None:
        return SessionAnalysisResultVO(
            code=404,
            message="session analysis snapshot not found",
            session_id=session["session_code"],
            report_date=str(session.get("report_date")) if session.get("report_date") else None,
            tenant_id=session.get("tenant_id"),
            app_code=session.get("app_code"),
            assistant_code=session.get("assistant_code"),
            channel=session.get("channel"),
            end_user_id=session.get("end_user_id"),
            has_snapshot=False,
            analysis=None,
        )

    analysis = _analysis_from_snapshot(latest_snapshot)
    return SessionAnalysisResultVO(
        session_id=session["session_code"],
        report_date=str(session.get("report_date")) if session.get("report_date") else None,
        tenant_id=session.get("tenant_id"),
        app_code=session.get("app_code"),
        assistant_code=session.get("assistant_code"),
        channel=session.get("channel"),
        end_user_id=session.get("end_user_id"),
        context_version=latest_snapshot.get("context_version"),
        has_snapshot=True,
        analysis=analysis,
    )


def bind_session(bind: SessionBindingDTO) -> SessionBindingVO:
    binding_type = str(bind.binding_type or "").strip().lower().replace("-", "_")
    if binding_type != "scenic_area":
        raise ValueError(f"Wanlv adapter does not support session binding type: {bind.binding_type}")

    store = AgentChatStore()
    session_code = resolve_session_code(
        session_id=bind.session_id,
        user_id=bind.user_id,
        report_date=bind.report_date,
        tenant_id=bind.tenant_id,
        app_code=bind.app_code,
        assistant_code=bind.assistant_code,
    )
    session_type = bind.session_type or "SCENIC_SERVICE"
    scenic_area_source = bind.source or "USER_CONFIRMED"
    scenic_area_confirmed = bind.confirmed if bind.confirmed is not None else 1

    session = store.ensure_session(
        session_code=session_code,
        user_id=bind.user_id,
        tenant_id=bind.tenant_id,
        app_code=bind.app_code,
        assistant_code=bind.assistant_code,
        channel=bind.channel,
        end_user_id=bind.end_user_id,
        report_date=bind.report_date,
        session_type=session_type,
        scenic_area_id=bind.target_id,
        context_json=bind.context_json,
        metadata_json=bind.metadata_json,
    )
    extra_json = session.get("extra_json") or {}
    if isinstance(extra_json, str):
        try:
            extra_json = json.loads(extra_json)
        except json.JSONDecodeError:
            extra_json = {}
    extra_json["scenic_area_source"] = scenic_area_source
    extra_json["scenic_area_confirmed"] = scenic_area_confirmed
    extra_json["scenic_area_bound_at"] = datetime.now().isoformat(timespec="seconds")
    context_json = store._merge_json_dict(
        session.get("context_json"),
        {
            "scenicAreaId": bind.target_id,
            "scenicAreaSource": scenic_area_source,
            "scenicAreaConfirmed": scenic_area_confirmed,
        },
    )
    store.update_session_scenic_area(
        session_id=session["id"],
        scenic_area_id=bind.target_id,
        session_type=session_type,
        context_json=context_json,
        metadata_json=bind.metadata_json,
        extra_json=extra_json,
    )
    logger.info(
        "[session scenic bind] session_id=%s scenic_area_id=%s source=%s confirmed=%s",
        session_code,
        bind.target_id,
        scenic_area_source,
        scenic_area_confirmed,
    )
    return SessionBindingVO(
        agent_session_id=session["id"],
        session_id=session_code,
        tenant_id=session.get("tenant_id") or bind.tenant_id,
        app_code=session.get("app_code") or bind.app_code,
        assistant_code=session.get("assistant_code") or bind.assistant_code,
        channel=session.get("channel") or bind.channel,
        end_user_id=session.get("end_user_id") or bind.end_user_id,
        binding_type=binding_type,
        target_id=bind.target_id,
        target_name=bind.target_name,
        source=scenic_area_source,
        confirmed=scenic_area_confirmed,
        session_type=session_type,
    )


def _resolve_session(
    store: AgentChatStore,
    user_id: int | None,
    report_date: str | None,
    session_id: str | None,
    tenant_id: str | None = None,
    app_code: str | None = None,
    assistant_code: str | None = None,
):
    if session_id:
        return store.get_session_by_code(
            session_id,
            tenant_id=tenant_id,
            app_code=app_code,
            assistant_code=assistant_code,
        )
    if user_id is None:
        return None
    target_session_code = resolve_session_code(
        session_id=None,
        user_id=user_id,
        report_date=report_date,
        tenant_id=tenant_id,
        app_code=app_code,
        assistant_code=assistant_code,
    )
    return store.get_session_by_code(
        target_session_code,
        tenant_id=tenant_id,
        app_code=app_code,
        assistant_code=assistant_code,
    )


def _resolve_requested_session_code(trigger: SessionAnalysisTriggerDTO) -> str:
    return resolve_session_code(
        session_id=trigger.session_id,
        user_id=trigger.user_id,
        report_date=trigger.report_date,
        tenant_id=trigger.tenant_id,
        app_code=trigger.app_code,
        assistant_code=trigger.assistant_code,
    )


def _analysis_from_snapshot(snapshot: dict | None) -> AgentSessionAnalysisVO | None:
    if not snapshot:
        return None
    profile_signal = snapshot.get("profile_signal_json") or {}
    structured_memory = snapshot.get("structured_memory_json") or {}
    if isinstance(profile_signal, str):
        profile_signal = json.loads(profile_signal or "{}")
    if isinstance(structured_memory, str):
        structured_memory = json.loads(structured_memory or "{}")
    return AgentSessionAnalysisVO(
        summary=snapshot.get("summary_text") or structured_memory.get("summary") or "",
        overall_sentiment=profile_signal.get("sentiment_label") or "neutral",
        sentiment_score=profile_signal.get("sentiment_score") or 50.0,
        focus_topics=profile_signal.get("focus_topics") or structured_memory.get("focus_topics") or [],
        interest_tags=profile_signal.get("interest_tags") or [],
        service_suggestions=profile_signal.get("service_needs") or structured_memory.get("service_suggestions") or [],
        knowledge_gap_points=profile_signal.get("knowledge_gaps") or structured_memory.get("knowledge_gap_points") or [],
    )
