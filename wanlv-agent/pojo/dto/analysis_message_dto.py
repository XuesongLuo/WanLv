from pydantic import BaseModel


class AnalysisMessageDTO(BaseModel):
    """会话分析入参中的消息结构。"""

    role: str
    content: str
