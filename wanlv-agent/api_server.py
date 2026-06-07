import os
from urllib.parse import unquote

from fastapi import FastAPI, File, UploadFile
from starlette.middleware.cors import CORSMiddleware

from agent.react_agent import ReactAgent
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO
from pojo.dto.agent_session_analysis_request_dto import AgentSessionAnalysisRequestDTO
from pojo.dto.session_analysis_trigger_dto import SessionAnalysisTriggerDTO
from pojo.dto.session_scenic_area_bind_dto import SessionScenicAreaBindDTO
from pojo.vo.agent_chat_response_vo import AgentChatResponseVO
from pojo.vo.agent_session_analysis_response_vo import AgentSessionAnalysisResponseVO
from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO
from pojo.vo.session_analysis_result_vo import SessionAnalysisResultVO
from pojo.vo.session_scenic_area_bind_vo import SessionScenicAreaBindVO
from pojo.vo.user_digital_profile_vo import UserDigitalProfileVO
from rag.vector_store import VectorStoreService
from service.agent_capability_service import generate_chat_response
from service.agent_session_service import (
    bind_session_scenic_area,
    query_session_analysis,
    trigger_session_analysis,
)
from service.session_analysis_service import build_session_analysis
from utils.agent_chat_store import AgentChatStore
from utils.config_handler import chroma_conf
from utils.db_initializer import init_agent_schema
from utils.logger_handler import logger
from utils.path_tool import get_abs_path

# 初始化 FastAPI 应用
app = FastAPI(title="智能客服 API", version="1.0")


@app.on_event("startup")
async def startup_init_agent_schema():
    init_agent_schema()

# 配置 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 ReactAgent 实例
agent = ReactAgent()
chat_store = AgentChatStore()


def get_upload_file_ext(raw_filename: str | None) -> str:
    """获取上传文件后缀，Agent 只根据后缀判断知识库文件格式。"""
    _, ext = os.path.splitext(unquote(raw_filename or ""))
    return ext.lower().lstrip(".")


def build_upload_filename(index: int, file_ext: str) -> str:
    """按上传顺序生成文件名，避免依赖转发链路中的原始文件名。"""
    return f"knowledge_{index + 1}.{file_ext}"


def empty_analysis() -> AgentSessionAnalysisVO:
    """异常场景下返回结构完整的默认分析结果。"""
    return AgentSessionAnalysisVO(
        summary="会话分析失败，暂无可用摘要。",
        overall_sentiment="neutral",
        sentiment_score=50.0,
        focus_topics=[],
        interest_tags=[],
        service_suggestions=[],
        knowledge_gap_points=[],
    )


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.post("/knowledge/upload")
async def upload_knowledge_documents(files: list[UploadFile] = File(...)):
    """
    上传知识库文档，保存逻辑参考 Streamlit 调试页 app.py。
    """
    try:
        data_dir = get_abs_path(chroma_conf["data_path"])
        os.makedirs(data_dir, exist_ok=True)

        allowed_types = {file_type.lower().lstrip(".") for file_type in chroma_conf["allow_knowledge_file_type"]}
        saved_files = []
        rejected_files = []

        for index, file in enumerate(files):
            file_ext = get_upload_file_ext(file.filename)

            # 重点：只允许配置中的知识库文件类型，避免误上传无关文件。
            if file_ext not in allowed_types:
                rejected_files.append(file.filename or "未命名文件")
                continue

            filename = build_upload_filename(index, file_ext)
            file_path = os.path.join(data_dir, filename)
            with open(file_path, "wb") as f:
                f.write(await file.read())
            saved_files.append(filename)

        if not saved_files:
            return {
                "code": 400,
                "message": "没有符合格式的知识库文档",
                "saved_files": saved_files,
                "rejected_files": rejected_files,
            }

        return {
            "code": 200,
            "message": "知识库文档上传成功",
            "saved_files": saved_files,
            "rejected_files": rejected_files,
        }
    except Exception as exc:
        logger.exception("知识库文档上传失败")
        return {"code": 500, "message": f"知识库文档上传失败: {exc}", "saved_files": [], "rejected_files": []}


@app.post("/knowledge/train")
async def train_knowledge_documents():
    """
    训练知识库文档，调用现有向量化逻辑处理 data 目录中的文档。
    """
    try:
        vs = VectorStoreService()
        vs.load_document()
        return {"code": 200, "message": "知识库训练完成"}
    except Exception as exc:
        logger.exception("知识库训练失败")
        return {"code": 500, "message": f"知识库训练失败: {exc}"}


@app.post("/chat", response_model=AgentChatResponseVO)
async def ask_question(request: AgentChatRequestDTO):
    """
    仅接收后端请求，调用问答能力并返回景区建议。
    """
    try:
        answer, detection = generate_chat_response(agent=agent, request=request)
    except Exception as exc:
        logger.exception("Agent 问答失败，session_id=%s", request.session_id)
        return AgentChatResponseVO(code=500, message=f"处理请求时发生错误: {exc}", response=str(exc))
    return AgentChatResponseVO(
        response=answer,
        detected_scenic_area_id=detection.scenic_area_id,
        detected_scenic_area_name=detection.scenic_area_name,
        detection_confidence=detection.detection_confidence,
        need_scenic_area_confirm=detection.need_scenic_area_confirm,
        session_type_suggestion=detection.session_type_suggestion,
    )


@app.get("/user-profile/{user_id}", response_model=UserDigitalProfileVO)
async def get_user_profile(user_id: int):
    profile = chat_store.get_user_profile_detail(user_id)
    if not profile:
        return UserDigitalProfileVO(userId=user_id)
    return UserDigitalProfileVO(**profile)


@app.post("/session-analysis/trigger", response_model=SessionAnalysisResultVO)
async def trigger_stored_session_analysis(request: SessionAnalysisTriggerDTO):
    return trigger_session_analysis(request)


@app.post("/session-analysis/query", response_model=SessionAnalysisResultVO)
async def query_stored_session_analysis(request: SessionAnalysisTriggerDTO):
    return query_session_analysis(request)


@app.post("/session/scenic-area/bind", response_model=SessionScenicAreaBindVO)
async def bind_stored_session_scenic_area(request: SessionScenicAreaBindDTO):
    return bind_session_scenic_area(request)


@app.post("/analyze-session", response_model=AgentSessionAnalysisResponseVO)
async def analyze_session(request: AgentSessionAnalysisRequestDTO):
    """
    直接消费后端传入的消息列表，返回结构化会话分析结果。
    """
    try:
        analysis = build_session_analysis(request)
        return AgentSessionAnalysisResponseVO(message="会话分析完成", analysis=analysis)
    except Exception as exc:
        logger.exception("会话分析失败，session_id=%s", request.session_id)
        return AgentSessionAnalysisResponseVO(
            code=500,
            message=f"会话分析失败: {exc}",
            analysis=empty_analysis(),
        )


@app.post("/clear-history")
async def clear_history(session_id: str = "default"):
    """
    清空指定会话的历史记录。
    """
    try:
        agent.clear_history(session_id)
        return {"status": "ok", "message": "历史记录已清空"}
    except Exception as exc:
        logger.exception("清空历史记录失败，session_id=%s", session_id)
        return {"status": "error", "message": f"清空历史记录时发生错误: {exc}"}


if __name__ == "__main__":
    import uvicorn
    from utils.print_log import print_art_1229

    print_art_1229()
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
