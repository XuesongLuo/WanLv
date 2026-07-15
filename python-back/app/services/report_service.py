from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppException
from app.domain.report.schemas import (
    AgentSessionAnalysisVO,
    SessionAnalysisReportVO,
    SessionAnalysisBatchVO,
    SessionAnalysisResultVO,
    SessionAnalysisStatsVO,
    SessionAnalysisTriggerRequest,
)
from app.domain.user.schemas import PageResultVO
from app.repositories.report_repository import ReportRepository


class ReportService:
    def __init__(self, session: Session | None = None) -> None:
        self.repository = ReportRepository(session) if session is not None else None

    def analyze_session(self, payload: SessionAnalysisTriggerRequest | None) -> AgentSessionAnalysisVO:
        request = payload or SessionAnalysisTriggerRequest()
        if request.userId is None:
            raise AppException("userId不能为空")

        body = self._build_agent_body(request)
        response = self._post_agent_json("/session-analysis/trigger", body)
        result = self._normalize_result(response)
        if result.code != 200:
            raise AppException(
                result.message or "Agent 会话分析触发失败",
                code=result.code,
                details=result.model_dump(mode="json"),
            )

        if result.analysis is None:
            raise AppException(result.message or "Agent 会话分析结果为空", details=result.model_dump(mode="json"))
        self._save_analysis_result(result, fallback_user_id=request.userId)
        return result.analysis

    def analyze_daily_sessions(self, payload: SessionAnalysisTriggerRequest | None) -> SessionAnalysisBatchVO:
        request = payload or SessionAnalysisTriggerRequest()
        # Keep parity with the current Java implementation: batch analysis is intentionally disabled.
        return SessionAnalysisBatchVO(reportDate=request.reportDate or date.today())

    def page_session_analysis_reports(
        self,
        *,
        page_num: int,
        page_size: int,
        user_id: int | None = None,
        report_date: str | None = None,
        session_code: str | None = None,
        sentiment: str | None = None,
    ) -> PageResultVO:
        self._require_repository()
        page_num = max(page_num, 1)
        page_size = min(max(page_size, 1), 100)
        total, rows = self.repository.page_session_analysis_reports(
            offset=(page_num - 1) * page_size,
            limit=page_size,
            user_id=user_id,
            report_date=report_date,
            session_code=session_code,
            sentiment=sentiment,
        )
        return PageResultVO(total=total, records=[row.model_dump() for row in rows])

    def get_session_analysis_report(self, report_id: int) -> SessionAnalysisReportVO:
        self._require_repository()
        report = self.repository.get_session_analysis_report_by_id(report_id)
        if report is None:
            raise AppException("会话分析报告不存在", code=404)
        return report

    def get_session_analysis_stats(
        self,
        *,
        user_id: int | None = None,
        report_date: str | None = None,
        session_code: str | None = None,
        sentiment: str | None = None,
    ) -> SessionAnalysisStatsVO:
        self._require_repository()
        return self.repository.get_session_analysis_stats(
            user_id=user_id,
            report_date=report_date,
            session_code=session_code,
            sentiment=sentiment,
        )

    def query_session_analysis(self, payload: SessionAnalysisTriggerRequest | None) -> SessionAnalysisResultVO:
        request = payload or SessionAnalysisTriggerRequest()
        response = self._post_agent_json("/session-analysis/query", self._build_agent_body(request))
        result = self._normalize_result(response)
        if result.code != 200:
            raise AppException(result.message, code=result.code, details=result.model_dump(mode="json"))
        self._save_analysis_result(result, fallback_user_id=request.userId)
        return result

    def _save_analysis_result(self, result: SessionAnalysisResultVO, *, fallback_user_id: int | None) -> None:
        if self.repository is not None:
            self.repository.upsert_session_analysis(result, fallback_user_id=fallback_user_id)

    def _require_repository(self) -> None:
        if self.repository is None:
            raise AppException("数据库会话不可用")

    def _build_agent_body(self, request: SessionAnalysisTriggerRequest) -> dict[str, Any]:
        return {
            "user_id": request.userId,
            "report_date": request.reportDate.isoformat() if request.reportDate else None,
            "session_id": request.sessionId,
            "force_reanalyze": bool(request.forceReanalyze),
            "tenant_id": request.tenantId,
            "app_code": request.appCode,
            "assistant_code": request.assistantCode,
        }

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
            raise AppException(f"Agent 会话分析触发失败: HTTP {exc.code}", details={"body": raw_body})
        except URLError as exc:
            raise AppException(f"调用 Agent 会话分析服务失败: {exc.reason}")
        except TimeoutError:
            raise AppException("Agent 会话分析服务响应超时，请稍后重试")

        if not raw_body.strip():
            raise AppException("Agent 会话分析服务返回为空")
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise AppException("Agent 会话分析响应解析失败", details={"error": str(exc)})
        if not isinstance(parsed, dict):
            raise AppException("Agent 会话分析响应格式不正确")
        return parsed

    def _normalize_analysis(self, analysis: dict[str, Any]) -> dict[str, Any]:
        return {
            "summary": analysis.get("summary"),
            "overallSentiment": analysis.get("overallSentiment") or analysis.get("overall_sentiment"),
            "sentimentScore": self._normalize_decimal(
                analysis.get("sentimentScore") if "sentimentScore" in analysis else analysis.get("sentiment_score")
            ),
            "focusTopics": self._normalize_list(analysis.get("focusTopics") or analysis.get("focus_topics")),
            "interestTags": self._normalize_list(analysis.get("interestTags") or analysis.get("interest_tags")),
            "serviceSuggestions": self._normalize_list(
                analysis.get("serviceSuggestions") or analysis.get("service_suggestions")
            ),
            "knowledgeGapPoints": self._normalize_list(
                analysis.get("knowledgeGapPoints") or analysis.get("knowledge_gap_points")
            ),
        }

    def _normalize_list(self, value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(item) for item in value if item is not None]
        if value is None:
            return []
        return [str(value)]

    def _normalize_decimal(self, value: Any) -> Decimal | None:
        if value is None or value == "":
            return None
        try:
            return Decimal(str(value))
        except Exception:
            return None

    def _normalize_result(self, response: dict[str, Any]) -> SessionAnalysisResultVO:
        analysis = response.get("analysis")
        normalized_analysis = None
        if isinstance(analysis, dict):
            normalized_analysis = AgentSessionAnalysisVO(**self._normalize_analysis(analysis))

        return SessionAnalysisResultVO(
            code=int(response.get("code") or 200),
            message=str(response.get("message") or response.get("msg") or "success"),
            sessionId=response.get("sessionId") or response.get("session_id"),
            reportDate=response.get("reportDate") or response.get("report_date"),
            tenantId=response.get("tenantId") or response.get("tenant_id"),
            appCode=response.get("appCode") or response.get("app_code"),
            assistantCode=response.get("assistantCode") or response.get("assistant_code"),
            channel=response.get("channel"),
            endUserId=response.get("endUserId") or response.get("end_user_id"),
            contextVersion=response.get("contextVersion") or response.get("context_version"),
            hasSnapshot=bool(response.get("hasSnapshot") if "hasSnapshot" in response else response.get("has_snapshot")),
            analysis=normalized_analysis,
        )
