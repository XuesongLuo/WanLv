from pydantic import BaseModel

from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO


class AgentSessionAnalysisResponseVO(BaseModel):
    """会话分析接口响应 VO。"""

    code: int = 200
    message: str = "请求成功"
    analysis: AgentSessionAnalysisVO
