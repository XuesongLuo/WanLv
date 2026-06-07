from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

from rag.rag_service import RagSummarizeService

rag = RagSummarizeService()


@tool(description="从向量存储中检索参考资料。若当前会话已绑定景区，工具会自动优先带上该景区名称进行检索。")
def rag_summarize(query: str) -> str:
    return rag.rag_summarize(query)


@tool(description="获取当前日期和时间，默认返回中国时区 Asia/Shanghai 的当前时间。")
def get_current_datetime() -> str:
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    return now.strftime("%Y-%m-%d %H:%M:%S %A %Z")
