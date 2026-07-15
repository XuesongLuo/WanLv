from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.report.schemas import (
    AgentSessionAnalysisVO,
    SessionAnalysisMetricVO,
    SessionAnalysisReportVO,
    SessionAnalysisStatsVO,
    SessionAnalysisTrendVO,
    SessionAnalysisResultVO,
)


class ReportRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_session_analysis(self, result: SessionAnalysisResultVO, *, fallback_user_id: int | None = None) -> None:
        if not result.sessionId or result.analysis is None:
            return

        analysis = result.analysis
        payload = {
            "session_code": result.sessionId,
            "user_id": fallback_user_id,
            "report_date": result.reportDate,
            "tenant_id": result.tenantId,
            "app_code": result.appCode,
            "assistant_code": result.assistantCode,
            "channel": result.channel,
            "end_user_id": result.endUserId,
            "context_version": result.contextVersion or 0,
            "has_snapshot": 1 if result.hasSnapshot else 0,
            "summary": analysis.summary,
            "overall_sentiment": analysis.overallSentiment,
            "sentiment_score": self._decimal_to_float(analysis.sentimentScore),
            "focus_topics_json": self._json_dump(analysis.focusTopics),
            "interest_tags_json": self._json_dump(analysis.interestTags),
            "service_suggestions_json": self._json_dump(analysis.serviceSuggestions),
            "knowledge_gap_points_json": self._json_dump(analysis.knowledgeGapPoints),
            "analysis_json": self._json_dump(analysis.model_dump(mode="json")),
        }
        self.session.execute(
            text(
                """
                insert into session_analysis_report (
                    session_code, user_id, report_date, tenant_id, app_code, assistant_code,
                    channel, end_user_id, context_version, has_snapshot, summary,
                    overall_sentiment, sentiment_score, focus_topics_json, interest_tags_json,
                    service_suggestions_json, knowledge_gap_points_json, analysis_json
                ) values (
                    :session_code, :user_id, :report_date, :tenant_id, :app_code, :assistant_code,
                    :channel, :end_user_id, :context_version, :has_snapshot, :summary,
                    :overall_sentiment, :sentiment_score, :focus_topics_json, :interest_tags_json,
                    :service_suggestions_json, :knowledge_gap_points_json, :analysis_json
                )
                on duplicate key update
                    user_id = values(user_id),
                    report_date = values(report_date),
                    tenant_id = values(tenant_id),
                    app_code = values(app_code),
                    assistant_code = values(assistant_code),
                    channel = values(channel),
                    end_user_id = values(end_user_id),
                    has_snapshot = values(has_snapshot),
                    summary = values(summary),
                    overall_sentiment = values(overall_sentiment),
                    sentiment_score = values(sentiment_score),
                    focus_topics_json = values(focus_topics_json),
                    interest_tags_json = values(interest_tags_json),
                    service_suggestions_json = values(service_suggestions_json),
                    knowledge_gap_points_json = values(knowledge_gap_points_json),
                    analysis_json = values(analysis_json),
                    update_time = now()
                """
            ),
            payload,
        )
        self.session.commit()

    def page_session_analysis_reports(
        self,
        *,
        offset: int,
        limit: int,
        user_id: int | None = None,
        report_date: str | None = None,
        session_code: str | None = None,
        sentiment: str | None = None,
    ) -> tuple[int, list[SessionAnalysisReportVO]]:
        where_sql, params = self._build_report_filters(
            user_id=user_id,
            report_date=report_date,
            session_code=session_code,
            sentiment=sentiment,
        )
        total = self.session.execute(
            text(f"select count(*) from session_analysis_report {where_sql}"),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select *
                from session_analysis_report
                {where_sql}
                order by report_date desc, update_time desc, id desc
                limit :limit offset :offset
                """
            ),
            {**params, "limit": limit, "offset": offset},
        ).mappings().all()
        return int(total), [self._build_report_vo(dict(row)) for row in rows]

    def get_session_analysis_report_by_id(self, report_id: int) -> SessionAnalysisReportVO | None:
        row = self.session.execute(
            text(
                """
                select *
                from session_analysis_report
                where id = :report_id
                limit 1
                """
            ),
            {"report_id": report_id},
        ).mappings().first()
        return self._build_report_vo(dict(row)) if row else None

    def get_session_analysis_stats(
        self,
        *,
        user_id: int | None = None,
        report_date: str | None = None,
        session_code: str | None = None,
        sentiment: str | None = None,
    ) -> SessionAnalysisStatsVO:
        where_sql, params = self._build_report_filters(
            user_id=user_id,
            report_date=report_date,
            session_code=session_code,
            sentiment=sentiment,
        )
        summary = self.session.execute(
            text(
                f"""
                select
                    count(*) as total_count,
                    count(distinct user_id) as user_count,
                    avg(sentiment_score) as avg_sentiment_score,
                    sum(case when overall_sentiment = 'positive' then 1 else 0 end) as positive_count,
                    sum(case when overall_sentiment = 'neutral' then 1 else 0 end) as neutral_count,
                    sum(case when overall_sentiment = 'negative' then 1 else 0 end) as negative_count
                from session_analysis_report
                {where_sql}
                """
            ),
            params,
        ).mappings().first()
        sentiment_rows = self.session.execute(
            text(
                f"""
                select coalesce(overall_sentiment, 'unknown') as label, count(*) as value
                from session_analysis_report
                {where_sql}
                group by coalesce(overall_sentiment, 'unknown')
                order by value desc
                """
            ),
            params,
        ).mappings().all()
        trend_rows = self.session.execute(
            text(
                f"""
                select report_date as trend_date, count(*) as report_count, avg(sentiment_score) as avg_score
                from session_analysis_report
                {where_sql}
                group by report_date
                order by report_date desc
                limit 7
                """
            ),
            params,
        ).mappings().all()
        return SessionAnalysisStatsVO(
            totalCount=int((summary or {}).get("total_count") or 0),
            userCount=int((summary or {}).get("user_count") or 0),
            avgSentimentScore=self._decimal_to_float((summary or {}).get("avg_sentiment_score")),
            positiveCount=int((summary or {}).get("positive_count") or 0),
            neutralCount=int((summary or {}).get("neutral_count") or 0),
            negativeCount=int((summary or {}).get("negative_count") or 0),
            sentimentDistribution=[
                SessionAnalysisMetricVO(label=str(row["label"]), value=int(row["value"] or 0))
                for row in sentiment_rows
            ],
            topFocusTopics=self._list_json_metric("focus_topics_json", where_sql, params),
            topInterestTags=self._list_json_metric("interest_tags_json", where_sql, params),
            trend=[
                SessionAnalysisTrendVO(
                    date=row["trend_date"],
                    count=int(row["report_count"] or 0),
                    avgSentimentScore=self._decimal_to_float(row.get("avg_score")),
                )
                for row in reversed(trend_rows)
                if row.get("trend_date") is not None
            ],
        )

    def _json_dump(self, value: Any) -> str:
        return json.dumps(value, ensure_ascii=False)

    def _decimal_to_float(self, value: Decimal | float | None) -> float | None:
        if value is None:
            return None
        return float(value)

    def _build_report_filters(
        self,
        *,
        user_id: int | None,
        report_date: str | None,
        session_code: str | None,
        sentiment: str | None,
    ) -> tuple[str, dict[str, Any]]:
        clauses: list[str] = []
        params: dict[str, Any] = {}
        if user_id is not None:
            clauses.append("user_id = :user_id")
            params["user_id"] = user_id
        if report_date:
            clauses.append("report_date = :report_date")
            params["report_date"] = report_date
        if session_code:
            clauses.append("session_code like :session_code")
            params["session_code"] = f"%{session_code.strip()}%"
        if sentiment:
            clauses.append("overall_sentiment = :sentiment")
            params["sentiment"] = sentiment
        return (f"where {' and '.join(clauses)}" if clauses else ""), params

    def _build_report_vo(self, row: dict[str, Any]) -> SessionAnalysisReportVO:
        analysis_json = self._json_load(row.get("analysis_json"), {})
        analysis_payload = {
            "summary": row.get("summary"),
            "overallSentiment": row.get("overall_sentiment"),
            "sentimentScore": row.get("sentiment_score"),
            "focusTopics": self._json_load(row.get("focus_topics_json"), []),
            "interestTags": self._json_load(row.get("interest_tags_json"), []),
            "serviceSuggestions": self._json_load(row.get("service_suggestions_json"), []),
            "knowledgeGapPoints": self._json_load(row.get("knowledge_gap_points_json"), []),
        }
        if isinstance(analysis_json, dict):
            analysis_payload.update(analysis_json)
        analysis = AgentSessionAnalysisVO(**analysis_payload)

        return SessionAnalysisReportVO(
            id=int(row["id"]),
            sessionId=str(row["session_code"]),
            userId=row.get("user_id"),
            reportDate=row.get("report_date"),
            tenantId=row.get("tenant_id"),
            appCode=row.get("app_code"),
            assistantCode=row.get("assistant_code"),
            channel=row.get("channel"),
            endUserId=row.get("end_user_id"),
            contextVersion=row.get("context_version"),
            hasSnapshot=bool(row.get("has_snapshot")),
            summary=row.get("summary"),
            overallSentiment=row.get("overall_sentiment"),
            sentimentScore=row.get("sentiment_score"),
            focusTopics=analysis.focusTopics,
            interestTags=analysis.interestTags,
            serviceSuggestions=analysis.serviceSuggestions,
            knowledgeGapPoints=analysis.knowledgeGapPoints,
            analysis=analysis,
            source=row.get("source"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _json_load(self, value: Any, default: Any) -> Any:
        if value is None:
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except (TypeError, json.JSONDecodeError):
            return default

    def _list_json_metric(
        self,
        column_name: str,
        where_sql: str,
        params: dict[str, Any],
        *,
        limit: int = 8,
    ) -> list[SessionAnalysisMetricVO]:
        rows = self.session.execute(
            text(
                f"""
                select jt.item as label, count(*) as value
                from session_analysis_report sar,
                     json_table(sar.{column_name}, '$[*]' columns (item varchar(191) path '$')) jt
                {where_sql.replace('where ', 'where ') if where_sql else ''}
                group by jt.item
                order by value desc, label asc
                limit :metric_limit
                """
            ),
            {**params, "metric_limit": limit},
        ).mappings().all()
        return [SessionAnalysisMetricVO(label=str(row["label"]), value=int(row["value"] or 0)) for row in rows]
