from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from utils.config_handler import load_agent_config, load_mysql_config


class AgentChatStore:
    """Agent 业务记忆仓储，和 LangChain SQLChatMessageHistory 配合使用。"""

    def __init__(self):
        mysql_config = load_mysql_config()
        self.host = mysql_config["mysql_host"]
        self.port = int(mysql_config["mysql_port"])
        self.user = mysql_config["mysql_user"]
        self.password = mysql_config["mysql_password"]
        self.database = mysql_config.get("mysql_agent_database") or mysql_config["mysql_database"]
        service_config = load_agent_config().get("service") or {}
        self.active_app_code = str(service_config.get("app_code") or "").strip() or None
        self.legacy_app_codes = [
            str(value).strip()
            for value in (service_config.get("legacy_app_codes") or [])
            if str(value).strip()
        ]

    def _connect(self):
        return pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            charset="utf8mb4",
            autocommit=False,
            cursorclass=DictCursor,
        )

    def ensure_session(
        self,
        *,
        session_code: str,
        user_id: int,
        tenant_id: str | None = None,
        app_code: str | None = None,
        assistant_code: str | None = None,
        channel: str | None = None,
        end_user_id: str | None = None,
        report_date: str | date | None = None,
        session_type: str = "CONSULTATION",
        scenic_area_id: int | None = None,
        user_name: str | None = None,
        user_nickname: str | None = None,
        age: int | None = None,
        gender: str | None = None,
        source_type: str | None = None,
        source_id: str | None = None,
        context_json: dict[str, Any] | None = None,
        metadata_json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        normalized_report_date = self._normalize_report_date(report_date)
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO agent_session (
                        session_code, tenant_id, app_code, assistant_code, channel, end_user_id,
                        user_id, user_name, user_nickname, age, gender,
                        report_date, source_type, source_id, session_type, scenic_area_id,
                        session_status, last_message_at, context_json, metadata_json
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'ACTIVE', NOW(), %s, %s)
                    ON DUPLICATE KEY UPDATE
                        tenant_id = COALESCE(VALUES(tenant_id), tenant_id),
                        app_code = COALESCE(VALUES(app_code), app_code),
                        assistant_code = COALESCE(VALUES(assistant_code), assistant_code),
                        channel = COALESCE(VALUES(channel), channel),
                        end_user_id = COALESCE(VALUES(end_user_id), end_user_id),
                        user_name = COALESCE(VALUES(user_name), user_name),
                        user_nickname = COALESCE(VALUES(user_nickname), user_nickname),
                        age = COALESCE(VALUES(age), age),
                        gender = COALESCE(VALUES(gender), gender),
                        report_date = COALESCE(VALUES(report_date), report_date),
                        source_type = COALESCE(VALUES(source_type), source_type),
                        source_id = COALESCE(VALUES(source_id), source_id),
                        session_type = VALUES(session_type),
                        scenic_area_id = COALESCE(VALUES(scenic_area_id), scenic_area_id),
                        context_json = COALESCE(VALUES(context_json), context_json),
                        metadata_json = COALESCE(VALUES(metadata_json), metadata_json),
                        last_message_at = NOW()
                    """,
                    (
                        session_code,
                        tenant_id,
                        app_code,
                        assistant_code,
                        channel,
                        end_user_id,
                        user_id,
                        user_name,
                        user_nickname,
                        age,
                        gender,
                        normalized_report_date,
                        source_type,
                        source_id,
                        session_type,
                        scenic_area_id,
                        json.dumps(context_json, ensure_ascii=False) if context_json is not None else None,
                        json.dumps(metadata_json, ensure_ascii=False) if metadata_json is not None else None,
                    ),
                )
                connection.commit()
                return self.get_session_by_code(
                    session_code,
                    tenant_id=tenant_id,
                    app_code=app_code,
                    assistant_code=assistant_code,
                    connection=connection,
                )

    def get_session_by_code(
        self,
        session_code: str,
        *,
        tenant_id: str | None = None,
        app_code: str | None = None,
        assistant_code: str | None = None,
        connection=None,
    ) -> dict[str, Any] | None:
        should_close = connection is None
        connection = connection or self._connect()
        try:
            with connection.cursor() as cursor:
                session_codes = self._session_code_candidates(session_code, app_code)
                placeholders = ", ".join(["%s"] * len(session_codes))
                sql = f"SELECT * FROM agent_session WHERE session_code IN ({placeholders})"
                params: list[Any] = list(session_codes)
                if tenant_id:
                    sql += " AND tenant_id = %s"
                    params.append(tenant_id)
                if app_code:
                    app_codes = self._app_code_candidates(app_code)
                    app_placeholders = ", ".join(["%s"] * len(app_codes))
                    sql += f" AND app_code IN ({app_placeholders})"
                    params.extend(app_codes)
                if assistant_code:
                    sql += " AND assistant_code = %s"
                    params.append(assistant_code)
                sql += " ORDER BY (session_code = %s) DESC"
                params.append(session_code)
                if app_code:
                    sql += ", (app_code = %s) DESC"
                    params.append(app_code)
                sql += " LIMIT 1"
                cursor.execute(sql, tuple(params))
                return cursor.fetchone()
        finally:
            if should_close:
                connection.close()

    def _session_code_candidates(self, session_code: str, app_code: str | None) -> list[str]:
        candidates = [session_code]
        if app_code:
            active_segment = f"app-{self._sanitize_scope_segment(app_code)}"
            for candidate_app_code in self._app_code_candidates(app_code):
                candidate_segment = f"app-{self._sanitize_scope_segment(candidate_app_code)}"
                candidate_code = session_code.replace(active_segment, candidate_segment)
                if candidate_code not in candidates:
                    candidates.append(candidate_code)
        return candidates

    def _app_code_candidates(self, app_code: str) -> list[str]:
        return [code for code in dict.fromkeys([app_code, self.active_app_code, *self.legacy_app_codes]) if code]

    @staticmethod
    def _sanitize_scope_segment(value: str) -> str:
        import re

        normalized = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(value).strip()).strip("-_.")
        return (normalized or "default").lower()[:32]

    def get_session_by_id(self, session_id: int) -> dict[str, Any] | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM agent_session WHERE id = %s", (session_id,))
                return cursor.fetchone()

    def list_visible_messages(self, session_id: int) -> list[dict[str, Any]]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM agent_message
                    WHERE session_id = %s AND is_visible_to_user = 1
                    ORDER BY message_no ASC, id ASC
                    """,
                    (session_id,),
                )
                return list(cursor.fetchall())

    def update_session_scenic_area(
        self,
        *,
        session_id: int,
        scenic_area_id: int,
        session_type: str,
        extra_json: dict[str, Any] | None = None,
        context_json: dict[str, Any] | None = None,
        metadata_json: dict[str, Any] | None = None,
    ) -> None:
        with self._connect() as connection:
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE agent_session
                        SET scenic_area_id = %s,
                            session_type = %s,
                            context_json = COALESCE(%s, context_json),
                            metadata_json = COALESCE(%s, metadata_json),
                            extra_json = %s,
                            update_time = NOW()
                        WHERE id = %s
                        """,
                        (
                            scenic_area_id,
                            session_type,
                            json.dumps(context_json, ensure_ascii=False) if context_json is not None else None,
                            json.dumps(metadata_json, ensure_ascii=False) if metadata_json is not None else None,
                            json.dumps(extra_json, ensure_ascii=False) if extra_json is not None else None,
                            session_id,
                        ),
                    )
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def merge_session_json_fields(
        self,
        *,
        session_id: int,
        context_json: dict[str, Any] | None = None,
        metadata_json: dict[str, Any] | None = None,
        extra_json: dict[str, Any] | None = None,
    ) -> None:
        session = self.get_session_by_id(session_id)
        if session is None:
            return

        merged_context = self._merge_json_dict(session.get("context_json"), context_json)
        merged_metadata = self._merge_json_dict(session.get("metadata_json"), metadata_json)
        merged_extra = self._merge_json_dict(session.get("extra_json"), extra_json)

        with self._connect() as connection:
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE agent_session
                        SET context_json = %s,
                            metadata_json = %s,
                            extra_json = %s,
                            update_time = NOW()
                        WHERE id = %s
                        """,
                        (
                            json.dumps(merged_context, ensure_ascii=False) if merged_context is not None else None,
                            json.dumps(merged_metadata, ensure_ascii=False) if merged_metadata is not None else None,
                            json.dumps(merged_extra, ensure_ascii=False) if merged_extra is not None else None,
                            session_id,
                        ),
                    )
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def append_visible_message(
        self,
        *,
        session_id: int,
        session_code: str,
        user_id: int,
        role: str,
        content: str,
        message_type: str = "text",
        raw_payload: dict[str, Any] | None = None,
    ) -> int:
        with self._connect() as connection:
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT COALESCE(MAX(message_no), 0) + 1 AS next_no FROM agent_message WHERE session_id = %s",
                        (session_id,),
                    )
                    next_no = int(cursor.fetchone()["next_no"])
                    cursor.execute(
                        """
                        INSERT INTO agent_message (
                            session_id, session_code, user_id, message_no, role,
                            message_type, content, raw_payload, is_visible_to_user
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 1)
                        """,
                        (
                            session_id,
                            session_code,
                            user_id,
                            next_no,
                            role,
                            message_type,
                            content,
                            json.dumps(raw_payload, ensure_ascii=False) if raw_payload else None,
                        ),
                    )
                    cursor.execute(
                        """
                        UPDATE agent_session
                        SET message_count = (
                            SELECT COUNT(*) FROM agent_message WHERE session_id = %s
                        ),
                        last_message_at = NOW()
                        WHERE id = %s
                        """,
                        (session_id, session_id),
                    )
                connection.commit()
                return next_no
            except Exception:
                connection.rollback()
                raise

    def get_latest_context_snapshot(self, session_code: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT *
                    FROM agent_context_snapshot
                    WHERE session_code = %s AND is_active = 1
                    ORDER BY context_version DESC
                    LIMIT 1
                    """,
                    (session_code,),
                )
                return cursor.fetchone()

    def save_context_snapshot(
        self,
        *,
        session_id: int,
        session_code: str,
        user_id: int,
        summary_text: str,
        structured_memory: dict[str, Any],
        profile_signal: dict[str, Any],
        source_message_to: int,
        model_name: str | None = None,
    ) -> int:
        session = self.get_session_by_code(session_code)
        next_version = int((session or {}).get("latest_context_version") or 0) + 1
        with self._connect() as connection:
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE agent_context_snapshot SET is_active = 0 WHERE session_id = %s",
                        (session_id,),
                    )
                    cursor.execute(
                        """
                        INSERT INTO agent_context_snapshot (
                            session_id, session_code, user_id, context_version,
                            compression_trigger, source_message_from, source_message_to,
                            summary_text, structured_memory_json, profile_signal_json,
                            token_estimate, model_name, quality_score, is_active
                        )
                        VALUES (%s, %s, %s, %s, 'MESSAGE_THRESHOLD', 1, %s, %s, %s, %s, %s, %s, 80.00, 1)
                        """,
                        (
                            session_id,
                            session_code,
                            user_id,
                            next_version,
                            source_message_to,
                            summary_text,
                            json.dumps(structured_memory, ensure_ascii=False),
                            json.dumps(profile_signal, ensure_ascii=False),
                            self._estimate_tokens(summary_text),
                            model_name,
                        ),
                    )
                    cursor.execute(
                        """
                        UPDATE agent_session
                        SET latest_context_version = %s,
                            current_topic = %s
                        WHERE id = %s
                        """,
                        (next_version, self._first_item(profile_signal.get("focus_topics")), session_id),
                    )
                connection.commit()
                return next_version
            except Exception:
                connection.rollback()
                raise

    def save_profile_snapshot_and_merge(
        self,
        *,
        session_id: int,
        session_code: str,
        user_id: int,
        summary_text: str,
        profile_signal: dict[str, Any],
        model_name: str | None = None,
    ) -> None:
        with self._connect() as connection:
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO agent_user_profile_snapshot (
                            user_id, session_id, session_code, snapshot_type,
                            interest_tags, focus_topics, service_needs, knowledge_gaps,
                            sentiment_label, sentiment_score, profile_signal_json,
                            summary_text, model_name
                        )
                        VALUES (%s, %s, %s, 'SESSION', %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            user_id,
                            session_id,
                            session_code,
                            json.dumps(profile_signal.get("interest_tags") or [], ensure_ascii=False),
                            json.dumps(profile_signal.get("focus_topics") or [], ensure_ascii=False),
                            json.dumps(profile_signal.get("service_needs") or [], ensure_ascii=False),
                            json.dumps(profile_signal.get("knowledge_gaps") or [], ensure_ascii=False),
                            profile_signal.get("sentiment_label"),
                            profile_signal.get("sentiment_score"),
                            json.dumps(profile_signal, ensure_ascii=False),
                            summary_text,
                            model_name,
                        ),
                    )
                    cursor.execute(
                        """
                        SELECT
                            interest_tags, focus_topics, service_needs, knowledge_gaps,
                            sentiment_label, sentiment_score, session_code, summary_text
                        FROM agent_user_profile_snapshot
                        WHERE user_id = %s
                        ORDER BY create_time DESC, id DESC
                        LIMIT 20
                        """,
                        (user_id,),
                    )
                    snapshots = cursor.fetchall()
                    merged_profile = self._merge_profile_snapshots(snapshots)
                    cursor.execute(
                        """
                        INSERT INTO agent_user_profile (
                            user_id, profile_version, profile_name, interest_tags, focus_topics,
                            service_needs, knowledge_gaps, travel_style, activity_level,
                            sentiment_tendency, sentiment_score_avg, profile_summary,
                            profile_json, source_session_count, last_session_id, last_profiled_at
                        )
                        VALUES (%s, 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                        ON DUPLICATE KEY UPDATE
                            profile_version = profile_version + 1,
                            profile_name = VALUES(profile_name),
                            interest_tags = VALUES(interest_tags),
                            focus_topics = VALUES(focus_topics),
                            service_needs = VALUES(service_needs),
                            knowledge_gaps = VALUES(knowledge_gaps),
                            travel_style = VALUES(travel_style),
                            activity_level = VALUES(activity_level),
                            sentiment_tendency = VALUES(sentiment_tendency),
                            sentiment_score_avg = VALUES(sentiment_score_avg),
                            profile_summary = VALUES(profile_summary),
                            profile_json = VALUES(profile_json),
                            source_session_count = VALUES(source_session_count),
                            last_session_id = VALUES(last_session_id),
                            last_profiled_at = NOW()
                        """,
                        (
                            user_id,
                            merged_profile.get("profile_name") or merged_profile.get("profileName"),
                            json.dumps(merged_profile.get("interestTags") or [], ensure_ascii=False),
                            json.dumps(merged_profile.get("focusTopics") or [], ensure_ascii=False),
                            json.dumps(merged_profile.get("serviceNeeds") or [], ensure_ascii=False),
                            json.dumps(merged_profile.get("knowledgeGaps") or [], ensure_ascii=False),
                            merged_profile.get("travelStyle"),
                            merged_profile.get("activityLevel"),
                            merged_profile.get("sentimentTendency"),
                            merged_profile.get("sentimentScoreAvg"),
                            merged_profile.get("profileSummary"),
                            json.dumps(merged_profile, ensure_ascii=False),
                            len(snapshots),
                            session_id,
                        ),
                    )
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def get_user_profile(self, user_id: int | None) -> dict[str, Any] | None:
        if user_id is None:
            return None
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM agent_user_profile WHERE user_id = %s", (user_id,))
                profile = cursor.fetchone()
        if not profile:
            return None
        if profile.get("profile_json"):
            parsed = self._json_loads(profile["profile_json"], {})
            if parsed:
                return parsed
        return {
            "interestTags": self._json_loads(profile.get("interest_tags"), []),
            "focusTopics": self._json_loads(profile.get("focus_topics"), []),
            "serviceNeeds": self._json_loads(profile.get("service_needs"), []),
            "knowledgeGaps": self._json_loads(profile.get("knowledge_gaps"), []),
            "travelStyle": profile.get("travel_style"),
            "activityLevel": profile.get("activity_level"),
            "sentimentTendency": profile.get("sentiment_tendency"),
            "profileSummary": profile.get("profile_summary"),
        }

    def get_user_profile_detail(self, user_id: int | None) -> dict[str, Any] | None:
        if user_id is None:
            return None

        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM agent_user_profile WHERE user_id = %s", (user_id,))
                profile = cursor.fetchone()

        if not profile:
            return None

        profile_json = self._json_loads(profile.get("profile_json"), None)
        last_profiled_at = profile.get("last_profiled_at")
        last_analyzed_date = last_profiled_at.date() if isinstance(last_profiled_at, datetime) else None

        score_value = profile.get("sentiment_score_avg")
        if isinstance(score_value, Decimal):
            score_value = float(score_value)

        return {
            "id": profile.get("id"),
            "userId": profile.get("user_id"),
            "profileName": profile.get("profile_name"),
            "interestTags": self._json_loads(profile.get("interest_tags"), []),
            "focusTopics": self._json_loads(profile.get("focus_topics"), []),
            "serviceNeeds": self._json_loads(profile.get("service_needs"), []),
            "knowledgeGaps": self._json_loads(profile.get("knowledge_gaps"), []),
            "travelStyle": profile.get("travel_style"),
            "activityLevel": profile.get("activity_level"),
            "sentimentTendency": profile.get("sentiment_tendency"),
            "sentimentScoreAvg": score_value,
            "profileScore": None,
            "sourceSessionCount": profile.get("source_session_count") or 0,
            "lastAnalyzedDate": last_analyzed_date,
            "profileJson": profile_json,
            "createTime": profile.get("create_time"),
            "updateTime": profile.get("update_time"),
        }

    def _merge_profile_snapshots(self, snapshots: list[dict[str, Any]]) -> dict[str, Any]:
        interest_tags = self._top_values(snapshots, "interest_tags", limit=10)
        focus_topics = self._top_values(snapshots, "focus_topics", limit=10)
        service_needs = self._top_values(snapshots, "service_needs", limit=8)
        knowledge_gaps = self._top_values(snapshots, "knowledge_gaps", limit=8)
        sentiment = self._resolve_sentiment(snapshots)
        sentiment_score_avg = self._average_score(snapshots)
        travel_style = self._resolve_travel_style(interest_tags, focus_topics)
        activity_level = self._resolve_activity_level(len(snapshots))
        profile_name = f"{travel_style}用户"
        profile_summary = (
            f"用户长期关注：{'、'.join(focus_topics[:4]) or '综合咨询'}；"
            f"兴趣标签：{'、'.join(interest_tags[:5]) or '暂无稳定标签'}；"
            f"服务需求：{'、'.join(service_needs[:3]) or '继续观察'}。"
        )
        return {
            "profile_name": profile_name,
            "profileName": profile_name,
            "interestTags": interest_tags,
            "focusTopics": focus_topics,
            "serviceNeeds": service_needs,
            "knowledgeGaps": knowledge_gaps,
            "travelStyle": travel_style,
            "activityLevel": activity_level,
            "sentimentTendency": sentiment,
            "sentimentScoreAvg": sentiment_score_avg,
            "profileSummary": profile_summary,
            "sourceSessionCount": len(snapshots),
        }

    def _top_values(self, snapshots: list[dict[str, Any]], field_name: str, limit: int) -> list[str]:
        counter: dict[str, int] = {}
        for snapshot in snapshots:
            for item in self._json_loads(snapshot.get(field_name), []):
                value = str(item).strip()
                if value:
                    counter[value] = counter.get(value, 0) + 1
        return [item for item, _ in sorted(counter.items(), key=lambda pair: pair[1], reverse=True)[:limit]]

    def _resolve_sentiment(self, snapshots: list[dict[str, Any]]) -> str:
        counter: dict[str, int] = {}
        for snapshot in snapshots:
            value = (snapshot.get("sentiment_label") or "").strip().lower()
            if value:
                counter[value] = counter.get(value, 0) + 1
        if not counter:
            return "neutral"
        return sorted(counter.items(), key=lambda pair: pair[1], reverse=True)[0][0]

    def _average_score(self, snapshots: list[dict[str, Any]]) -> float | None:
        scores = []
        for snapshot in snapshots:
            score = snapshot.get("sentiment_score")
            if isinstance(score, Decimal):
                score = float(score)
            if isinstance(score, (int, float)):
                scores.append(float(score))
        if not scores:
            return None
        return round(sum(scores) / len(scores), 2)

    def _resolve_travel_style(self, interest_tags: list[str], focus_topics: list[str]) -> str:
        text = ",".join(interest_tags + focus_topics)
        if any(keyword in text for keyword in ("亲子", "儿童", "孩子", "家庭")):
            return "亲子游"
        if any(keyword in text for keyword in ("历史", "文化", "建筑", "讲解")):
            return "文化深度游"
        if any(keyword in text for keyword in ("门票", "价格", "优惠", "预算")):
            return "价格敏感型"
        if any(keyword in text for keyword in ("路线", "行程", "规划")):
            return "路线规划型"
        return "综合咨询型"

    def _resolve_activity_level(self, source_count: int) -> str:
        if source_count >= 10:
            return "高活跃"
        if source_count >= 3:
            return "中活跃"
        return "低活跃"

    def _json_loads(self, value: Any, default: Any) -> Any:
        if value is None:
            return default
        if isinstance(value, (list, dict)):
            return value
        try:
            return json.loads(value)
        except (TypeError, json.JSONDecodeError):
            return default

    def _merge_json_dict(self, original: Any, patch: dict[str, Any] | None) -> dict[str, Any] | None:
        base = self._json_loads(original, None)
        if not isinstance(base, dict):
            base = {}
        if not patch:
            return base or None
        merged = dict(base)
        merged.update(patch)
        return merged

    def _normalize_report_date(self, value: str | date | None) -> date | None:
        if value is None or isinstance(value, date):
            return value
        try:
            return datetime.strptime(str(value), "%Y-%m-%d").date()
        except ValueError:
            return None

    def _estimate_tokens(self, text: str) -> int:
        return max(1, len(text or "") // 2)

    def _first_item(self, values: Any) -> str | None:
        if isinstance(values, list) and values:
            return str(values[0])[:100]
        return None
