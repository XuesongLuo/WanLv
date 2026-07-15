from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, require_super_admin
from app.core.response import success_response
from app.db.session import get_db
from app.domain.report.schemas import (
    AgentChatRequest,
    SessionAnalysisTriggerRequest,
    SessionBindingRequest,
)
from app.services.agent_gateway_service import AgentGatewayService
from app.services.agent_tool_manifest_service import AgentToolManifestService
from app.services.report_service import ReportService

router = APIRouter(prefix="/agent")


@router.get("/external-tools/manifest")
async def get_external_tool_manifest():
    return success_response(AgentToolManifestService().get_manifest())


@router.post("/chat")
async def chat(payload: AgentChatRequest, db: Session = Depends(get_db)):
    return success_response(AgentGatewayService(db).chat(payload).model_dump())


@router.post("/session/bind")
async def bind_session(payload: SessionBindingRequest):
    return success_response(AgentGatewayService().bind_session(payload).model_dump())


@router.post("/session-analysis")
async def analyze_session(
    payload: SessionAnalysisTriggerRequest,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return success_response(ReportService(db).analyze_session(payload).model_dump())


@router.post("/session-analysis/daily")
async def analyze_daily_sessions(
    payload: SessionAnalysisTriggerRequest | None = None,
    _: CurrentUser = Depends(require_super_admin),
):
    return success_response(ReportService().analyze_daily_sessions(payload).model_dump())


@router.get("/session-analysis/reports")
async def page_session_analysis_reports(
    pageNum: int = 1,
    pageSize: int = 10,
    userId: int | None = None,
    reportDate: str | None = None,
    sessionCode: str | None = None,
    sentiment: str | None = None,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return success_response(
        ReportService(db)
        .page_session_analysis_reports(
            page_num=pageNum,
            page_size=pageSize,
            user_id=userId,
            report_date=reportDate,
            session_code=sessionCode,
            sentiment=sentiment,
        )
        .model_dump()
    )


@router.get("/session-analysis/stats")
async def get_session_analysis_stats(
    userId: int | None = None,
    reportDate: str | None = None,
    sessionCode: str | None = None,
    sentiment: str | None = None,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return success_response(
        ReportService(db)
        .get_session_analysis_stats(
            user_id=userId,
            report_date=reportDate,
            session_code=sessionCode,
            sentiment=sentiment,
        )
        .model_dump()
    )


@router.get("/session-analysis/reports/{report_id}")
async def get_session_analysis_report(
    report_id: int,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return success_response(ReportService(db).get_session_analysis_report(report_id).model_dump())


@router.post("/session-analysis/query")
async def query_session_analysis(
    payload: SessionAnalysisTriggerRequest,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    return success_response(ReportService(db).query_session_analysis(payload).model_dump())
