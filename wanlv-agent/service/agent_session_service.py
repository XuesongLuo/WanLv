from __future__ import annotations

import json
from datetime import datetime

from pojo.dto.agent_session_analysis_request_dto import AgentSessionAnalysisRequestDTO
from pojo.dto.analysis_message_dto import AnalysisMessageDTO
from pojo.dto.session_analysis_trigger_dto import SessionAnalysisTriggerDTO
from pojo.dto.session_scenic_area_bind_dto import SessionScenicAreaBindDTO
from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO
from pojo.vo.session_analysis_result_vo import SessionAnalysisResultVO
from pojo.vo.session_scenic_area_bind_vo import SessionScenicAreaBindVO
from service.session_analysis_service import build_session_analysis
from utils.agent_chat_store import AgentChatStore
from utils.logger_handler import logger


def trigger_session_analysis(trigger: SessionAnalysisTriggerDTO) -> SessionAnalysisResultVO:
    store = AgentChatStore()
    session = _resolve_session(store, trigger.user_id, trigger.report_date, trigger.session_id)
    if session is None:
        return SessionAnalysisResultVO(
            code=404,
            message="session not found",
            session_id=trigger.session_id or _build_session_code(trigger.user_id, trigger.report_date),
            report_date=trigger.report_date,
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
            has_snapshot=False,
            analysis=None,
        )

    request = AgentSessionAnalysisRequestDTO(
        user_id=session["user_id"],
        report_date=str(session.get("report_date") or ""),
        session_id=session["session_code"],
        scenic_area_id=session.get("scenic_area_id"),
        session_type=session.get("session_type") or "CONSULTATION",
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
        context_version=context_version,
        has_snapshot=True,
        analysis=analysis,
    )


def query_session_analysis(trigger: SessionAnalysisTriggerDTO) -> SessionAnalysisResultVO:
    store = AgentChatStore()
    session = _resolve_session(store, trigger.user_id, trigger.report_date, trigger.session_id)
    if session is None:
        return SessionAnalysisResultVO(
            code=404,
            message="session not found",
            session_id=trigger.session_id or _build_session_code(trigger.user_id, trigger.report_date),
            report_date=trigger.report_date,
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
            has_snapshot=False,
            analysis=None,
        )

    analysis = _analysis_from_snapshot(latest_snapshot)
    return SessionAnalysisResultVO(
        session_id=session["session_code"],
        report_date=str(session.get("report_date")) if session.get("report_date") else None,
        context_version=latest_snapshot.get("context_version"),
        has_snapshot=True,
        analysis=analysis,
    )


def bind_session_scenic_area(bind: SessionScenicAreaBindDTO) -> SessionScenicAreaBindVO:
    store = AgentChatStore()
    session_code = bind.session_id or _build_session_code(bind.user_id, bind.report_date)
    session_type = bind.session_type or "SCENIC_SERVICE"
    scenic_area_source = bind.scenic_area_source or "USER_CONFIRMED"
    scenic_area_confirmed = bind.scenic_area_confirmed if bind.scenic_area_confirmed is not None else 1

    session = store.ensure_session(
        session_code=session_code,
        user_id=bind.user_id,
        report_date=bind.report_date,
        session_type=session_type,
        scenic_area_id=bind.scenic_area_id,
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
    store.update_session_scenic_area(
        session_id=session["id"],
        scenic_area_id=bind.scenic_area_id,
        session_type=session_type,
        extra_json=extra_json,
    )
    logger.info(
        "[session scenic bind] session_id=%s scenic_area_id=%s source=%s confirmed=%s",
        session_code,
        bind.scenic_area_id,
        scenic_area_source,
        scenic_area_confirmed,
    )
    return SessionScenicAreaBindVO(
        agent_session_id=session["id"],
        session_id=session_code,
        scenic_area_id=bind.scenic_area_id,
        scenic_area_source=scenic_area_source,
        scenic_area_confirmed=scenic_area_confirmed,
        session_type=session_type,
    )


def _resolve_session(store: AgentChatStore, user_id: int | None, report_date: str | None, session_id: str | None):
    if session_id:
        return store.get_session_by_code(session_id)
    if user_id is None:
        return None
    target_session_code = _build_session_code(user_id, report_date)
    return store.get_session_by_code(target_session_code)


def _build_session_code(user_id: int | None, report_date: str | None) -> str:
    if user_id is None:
        return "unknown"
    date_text = report_date or datetime.now().strftime("%Y-%m-%d")
    compact_date = date_text.replace("-", "")
    return f"session_{compact_date}_{user_id}"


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
