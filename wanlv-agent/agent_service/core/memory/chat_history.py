from __future__ import annotations

from urllib.parse import quote_plus

from langchain_community.chat_message_histories import SQLChatMessageHistory

from agent_service.repositories.mysql.agent_chat_store import AgentChatStore
from model.factory import chat_mod
from pojo.dto.agent_session_analysis_request_dto import AgentSessionAnalysisRequestDTO
from pojo.dto.analysis_message_dto import AnalysisMessageDTO
from service.session_analysis_service import build_session_analysis
from utils.config_handler import load_mysql_config, load_rag_config
from utils.logger_handler import logger


class ChatHistoryManager:
    """LangChain 历史管理器，同时维护 Agent 业务摘要和用户画像。"""

    def __init__(self):
        mysql_config = load_mysql_config()
        agent_database = mysql_config.get("mysql_agent_database") or mysql_config["mysql_database"]
        password = quote_plus(str(mysql_config["mysql_password"]))
        self.db_url = (
            f"mysql+pymysql://{mysql_config['mysql_user']}:{password}"
            f"@{mysql_config['mysql_host']}:{mysql_config['mysql_port']}/{agent_database}"
        )
        self.langchain_table = mysql_config.get("mysql_langchain_history_table", "agent_langchain_message")

        self.rag_config = load_rag_config()
        self.is_history = self.rag_config.get("is_history", True)
        self.summary_frequency = int(self.rag_config.get("summary_frequency", 4))
        self.recent_history_messages = int(self.rag_config.get("recent_history_messages", 8))

        self.chat_model = chat_mod
        self.store = AgentChatStore()

    def get_message_history(self, session_id: str):
        return SQLChatMessageHistory(
            session_id=session_id,
            connection=self.db_url,
            table_name=self.langchain_table,
        )

    def clear_message_history(self, session_id: str):
        history = self.get_message_history(session_id)
        history.clear()

    def get_formatted_messages(self, session_id: str):
        if not self.is_history:
            return []

        history = self.get_message_history(session_id)
        raw_messages = history.messages
        messages = []

        latest_snapshot = self.store.get_latest_context_snapshot(session_id)
        if latest_snapshot and latest_snapshot.get("summary_text"):
            messages.append(
                {
                    "role": "system",
                    "content": f"历史上下文摘要：{latest_snapshot['summary_text']}",
                }
            )
            raw_messages = raw_messages[-self.recent_history_messages :]

        for msg in raw_messages:
            messages.append(self._convert_langchain_message(msg))
        return messages

    def save_message_history(
        self,
        session_id: str,
        query: str,
        response: str,
        *,
        user_id: int | None = None,
        tenant_id: str | None = None,
        app_code: str | None = None,
        assistant_code: str | None = None,
        channel: str | None = None,
        end_user_id: str | None = None,
        report_date: str | None = None,
        scenic_area_id: int | None = None,
        session_type: str = "CONSULTATION",
        user_name: str | None = None,
        user_nickname: str | None = None,
        age: int | None = None,
        gender: str | None = None,
        message_type: str = "text",
        context_json: dict | None = None,
        metadata_json: dict | None = None,
    ):
        if not self.is_history:
            return

        history = self.get_message_history(session_id)
        history.add_user_message(query)
        history.add_ai_message(response)

        session = None
        if user_id is not None:
            try:
                session = self.store.ensure_session(
                    session_code=session_id,
                    user_id=user_id,
                    tenant_id=tenant_id,
                    app_code=app_code,
                    assistant_code=assistant_code,
                    channel=channel,
                    end_user_id=end_user_id,
                    report_date=report_date,
                    session_type=session_type,
                    scenic_area_id=scenic_area_id,
                    user_name=user_name,
                    user_nickname=user_nickname,
                    age=age,
                    gender=gender,
                    context_json=context_json,
                    metadata_json=metadata_json,
                )
                self.store.append_visible_message(
                    session_id=session["id"],
                    session_code=session_id,
                    user_id=user_id,
                    role="user",
                    content=query,
                    message_type=message_type,
                )
                self.store.append_visible_message(
                    session_id=session["id"],
                    session_code=session_id,
                    user_id=user_id,
                    role="assistant",
                    content=response,
                    message_type="text",
                )
            except Exception:
                logger.exception("保存 Agent 业务聊天记录失败，session_id=%s", session_id)

        if session and self._should_generate_summary(session_id, len(history.messages)):
            try:
                self._generate_summary(
                    session_id=session_id,
                    user_id=user_id,
                    report_date=report_date,
                    scenic_area_id=scenic_area_id,
                    session_type=session_type,
                    session=session,
                )
            except Exception:
                logger.exception("生成 Agent 上下文摘要失败，session_id=%s", session_id)

    def _should_generate_summary(self, session_id: str, message_count: int) -> bool:
        if not self.is_history or self.summary_frequency <= 0:
            return False

        snapshot = self.store.get_latest_context_snapshot(session_id)
        latest_version = int((snapshot or {}).get("context_version") or 0)
        next_threshold = (latest_version + 1) * self.summary_frequency
        return message_count >= next_threshold

    def _generate_summary(
        self,
        *,
        session_id: str,
        user_id: int,
        report_date: str | None,
        scenic_area_id: int | None,
        session_type: str,
        session: dict,
    ) -> str:
        history = self.get_message_history(session_id)
        analysis_messages = [
            AnalysisMessageDTO(**self._convert_langchain_message(msg))
            for msg in history.messages
        ]

        analysis = build_session_analysis(
            AgentSessionAnalysisRequestDTO(
                user_id=user_id,
                report_date=report_date or "",
                session_id=session_id,
                scenic_area_id=scenic_area_id,
                session_type=session_type,
                tenant_id=session.get("tenant_id"),
                app_code=session.get("app_code"),
                assistant_code=session.get("assistant_code"),
                channel=session.get("channel"),
                end_user_id=session.get("end_user_id"),
                context_json=self.store._json_loads(session.get("context_json"), None),
                metadata_json=self.store._json_loads(session.get("metadata_json"), None),
                messages=analysis_messages,
            )
        )
        structured_memory = {
            "summary": analysis.summary,
            "focus_topics": analysis.focus_topics,
            "service_suggestions": analysis.service_suggestions,
            "knowledge_gap_points": analysis.knowledge_gap_points,
        }
        profile_signal = {
            "interest_tags": analysis.interest_tags,
            "focus_topics": analysis.focus_topics,
            "service_needs": analysis.service_suggestions,
            "knowledge_gaps": analysis.knowledge_gap_points,
            "sentiment_label": analysis.overall_sentiment,
            "sentiment_score": analysis.sentiment_score,
        }
        self.store.save_context_snapshot(
            session_id=session["id"],
            session_code=session_id,
            user_id=user_id,
            summary_text=analysis.summary,
            structured_memory=structured_memory,
            profile_signal=profile_signal,
            source_message_to=len(history.messages),
            model_name=getattr(self.chat_model, "model_name", None),
        )
        self.store.save_profile_snapshot_and_merge(
            session_id=session["id"],
            session_code=session_id,
            user_id=user_id,
            summary_text=analysis.summary,
            profile_signal=profile_signal,
            model_name=getattr(self.chat_model, "model_name", None),
        )
        return analysis.summary

    def _convert_langchain_message(self, msg) -> dict[str, str]:
        class_name = msg.__class__.__name__
        if "Human" in class_name or "User" in class_name:
            role = "user"
        elif "AI" in class_name or "Assistant" in class_name:
            role = "assistant"
        else:
            role = "system"
        return {"role": role, "content": msg.content}
