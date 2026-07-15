from fastapi import APIRouter

from agent_service.api.runtime import chat_store, get_agent
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO
from pojo.vo.agent_chat_response_vo import AgentChatResponseVO
from pojo.vo.user_digital_profile_vo import UserDigitalProfileVO
from service.agent_capability_service import generate_chat_response
from utils.config_handler import get_agent_service_capabilities, get_agent_service_metadata
from utils.logger_handler import logger

router = APIRouter()


@router.get("/health")
async def health_check():
    return {"status": "ok"}


@router.get("/service/meta")
async def get_service_meta():
    return get_agent_service_metadata()


@router.get("/service/capabilities")
async def get_service_capabilities():
    return get_agent_service_capabilities()


@router.post("/chat", response_model=AgentChatResponseVO)
async def ask_question(request: AgentChatRequestDTO):
    try:
        answer, detection = generate_chat_response(agent=get_agent(), request=request)
    except Exception as exc:
        logger.exception("Agent 问答失败，session_id=%s", request.session_id)
        return AgentChatResponseVO(
            code=500,
            message=f"处理请求时发生错误: {exc}",
            session_id=request.session_id or "session_unknown",
            tenant_id=request.tenant_id,
            app_code=request.app_code,
            assistant_code=request.assistant_code,
            channel=request.channel,
            end_user_id=request.end_user_id,
            response=str(exc),
        )

    return AgentChatResponseVO(
        session_id=request.session_id or "session_unknown",
        tenant_id=request.tenant_id,
        app_code=request.app_code,
        assistant_code=request.assistant_code,
        channel=request.channel,
        end_user_id=request.end_user_id,
        response=answer,
        detected_scenic_area_id=detection.scenic_area_id,
        detected_scenic_area_name=detection.scenic_area_name,
        detection_confidence=detection.detection_confidence,
        need_scenic_area_confirm=detection.need_scenic_area_confirm,
        session_type_suggestion=detection.session_type_suggestion,
    )


@router.get("/user-profile/{user_id}", response_model=UserDigitalProfileVO)
async def get_user_profile(user_id: int):
    profile = chat_store.get_user_profile_detail(user_id)
    if not profile:
        return UserDigitalProfileVO(userId=user_id)
    return UserDigitalProfileVO(**profile)


@router.post("/clear-history")
async def clear_history(session_id: str = "default"):
    try:
        get_agent().clear_history(session_id)
        return {"status": "ok", "message": "历史记录已清空。"}
    except Exception as exc:
        logger.exception("清空历史记录失败，session_id=%s", session_id)
        return {"status": "error", "message": f"清空历史记录时发生错误: {exc}"}
