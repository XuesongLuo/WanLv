from typing import TYPE_CHECKING

from fastapi import HTTPException

from agent_service.repositories.mysql import AgentChatStore
from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO
from utils.config_handler import get_agent_service_metadata

if TYPE_CHECKING:
    from agent.react_agent import ReactAgent


agent: "ReactAgent | None" = None
chat_store = AgentChatStore()


def get_agent() -> "ReactAgent":
    global agent
    if agent is None:
        from agent.react_agent import ReactAgent

        agent = ReactAgent()
    return agent


def ensure_feature_enabled(feature: str) -> None:
    supported_features = set(get_agent_service_metadata().get("supported_features") or [])
    if feature not in supported_features:
        raise HTTPException(status_code=404, detail=f"Agent feature is not enabled: {feature}")


def empty_analysis() -> AgentSessionAnalysisVO:
    return AgentSessionAnalysisVO(
        summary="会话分析失败，暂无可用摘要。",
        overall_sentiment="neutral",
        sentiment_score=50.0,
        focus_topics=[],
        interest_tags=[],
        service_suggestions=[],
        knowledge_gap_points=[],
    )
