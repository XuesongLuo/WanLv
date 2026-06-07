from pydantic import BaseModel


class AgentSessionAnalysisVO(BaseModel):
    """会话分析明细 VO。"""

    summary: str
    overall_sentiment: str
    sentiment_score: float
    focus_topics: list[str]
    interest_tags: list[str]
    service_suggestions: list[str]
    knowledge_gap_points: list[str]
