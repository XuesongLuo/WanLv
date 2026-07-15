from datetime import datetime
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

from utils.logger_handler import logger

if TYPE_CHECKING:
    from rag.rag_service import RagSummarizeService

_rag_service: "RagSummarizeService | None" = None


def get_rag_service() -> "RagSummarizeService":
    global _rag_service
    if _rag_service is None:
        from rag.rag_service import RagSummarizeService

        _rag_service = RagSummarizeService()
    return _rag_service


@tool(description="从向量存储中检索参考资料。若当前会话已绑定景区，工具会自动优先带上该景区名称进行检索。")
def rag_summarize(query: str) -> str:
    try:
        return get_rag_service().rag_summarize(query)
    except Exception as exc:
        logger.exception("[rag_summarize] RAG service unavailable")
        return f"知识库检索暂不可用，请基于已有上下文回答。错误类型：{exc.__class__.__name__}"


@tool(description="获取当前日期和时间，默认返回中国时区 Asia/Shanghai 的当前时间。")
def get_current_datetime() -> str:
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    return now.strftime("%Y-%m-%d %H:%M:%S %A %Z")
