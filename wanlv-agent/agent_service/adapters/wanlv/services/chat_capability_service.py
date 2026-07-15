from typing import TYPE_CHECKING

from agent_service.adapters.wanlv.clients import BackendRequestContext, backend_request_scope
from agent_service.adapters.wanlv.services.context_builder import build_chat_context, build_runtime_context
from agent_service.core.session import resolve_session_code
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO
from pojo.entity.scenic_area_detection import ScenicAreaDetection
from utils.logger_handler import logger
from utils.prompt_loader import requires_knowledge_retrieval

if TYPE_CHECKING:
    from agent.react_agent import ReactAgent


def generate_chat_response(agent: "ReactAgent", request: AgentChatRequestDTO) -> tuple[str, ScenicAreaDetection]:
    """Call the chat agent and return a project-specific scenic hint."""
    actual_query = request.voice_text.strip() if request.voice_text and request.voice_text.strip() else request.query.strip()
    session_code = resolve_session_code(
        session_id=request.session_id,
        user_id=request.user_id,
        report_date=request.report_date,
        tenant_id=request.tenant_id,
        app_code=request.app_code,
        assistant_code=request.assistant_code,
    )
    request.session_id = session_code
    detection = ScenicAreaDetection(
        scenic_area_id=request.scenic_area_id,
        scenic_area_name=request.scenic_area_name,
        detection_confidence=request.detection_confidence,
        need_scenic_area_confirm=request.need_scenic_area_confirm,
        session_type_suggestion=request.session_type_suggestion,
    )
    context_note = build_chat_context(request=request, detection=detection)
    runtime_context = build_runtime_context(request=request, detection=detection)

    if requires_knowledge_retrieval(actual_query):
        from agent_service.core.tools.builtin_tools import get_rag_service

        retrieval_query = actual_query
        if detection.scenic_area_name and detection.scenic_area_name not in retrieval_query:
            retrieval_query = f"{detection.scenic_area_name} {retrieval_query}"
        logger.info("[forced RAG] knowledge request detected: query=%s", retrieval_query)
        knowledge_context = get_rag_service().build_knowledge_context(retrieval_query)
        if not knowledge_context:
            logger.warning("[forced RAG] no knowledge documents found: query=%s", retrieval_query)
            return "当前景区知识库暂未找到相关资料。", detection
        context_note = (
            f"{context_note}\n\n{knowledge_context}\n\n"
            "回答要求：优先且严格依据以上知识库资料回答；保留与问题相关的精确数字、时间、"
            "地点和限制条件，不得用模型自身常识替换资料内容。"
        )

    backend_context = BackendRequestContext(
        session_code=session_code,
        tenant_id=request.tenant_id,
        app_code=request.app_code,
        assistant_code=request.assistant_code,
        channel=request.channel,
        end_user_id=request.end_user_id,
        user_id=request.user_id,
        scenic_area_id=request.scenic_area_id,
    )
    with backend_request_scope(backend_context):
        answer = agent.execute_invoke(
            actual_query,
            session_code,
            context_note=context_note,
            user_id=request.user_id,
            tenant_id=request.tenant_id,
            app_code=request.app_code,
            assistant_code=request.assistant_code,
            channel=request.channel,
            end_user_id=request.end_user_id,
            report_date=request.report_date,
            scenic_area_id=request.scenic_area_id,
            scenic_area_name=request.scenic_area_name,
            session_type=detection.session_type_suggestion,
            user_name=request.user_name,
            user_nickname=request.user_nickname,
            age=request.age,
            gender=request.gender,
            message_type=request.message_type,
            context_json=request.context_json,
            metadata_json=request.metadata_json,
            runtime_context_payload=runtime_context,
        )
    return answer, detection
