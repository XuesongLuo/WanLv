from typing import TYPE_CHECKING

from agent_service.adapters.registry import get_adapter_attr
from agent_service.core.chat import build_base_chat_context, build_base_runtime_context
from agent_service.core.session import resolve_session_code
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO
from pojo.entity.scenic_area_detection import ScenicAreaDetection
from utils.config_handler import get_agent_service_metadata

if TYPE_CHECKING:
    from agent.react_agent import ReactAgent


def generate_chat_response(agent: "ReactAgent", request: AgentChatRequestDTO) -> tuple[str, ScenicAreaDetection]:
    adapter_generate_chat_response = get_adapter_attr(
        get_agent_service_metadata().get("adapter_code"),
        "services.chat_capability_service",
        "generate_chat_response",
    )
    if callable(adapter_generate_chat_response):
        return adapter_generate_chat_response(agent=agent, request=request)

    return generate_generic_chat_response(agent=agent, request=request)


def generate_generic_chat_response(agent: "ReactAgent", request: AgentChatRequestDTO) -> tuple[str, ScenicAreaDetection]:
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
    answer = agent.execute_invoke(
        actual_query,
        session_code,
        context_note=build_generic_chat_context(request),
        user_id=request.user_id,
        tenant_id=request.tenant_id,
        app_code=request.app_code,
        assistant_code=request.assistant_code,
        channel=request.channel,
        end_user_id=request.end_user_id,
        report_date=request.report_date,
        user_name=request.user_name,
        user_nickname=request.user_nickname,
        age=request.age,
        gender=request.gender,
        message_type=request.message_type,
        context_json=request.context_json,
        metadata_json=request.metadata_json,
        runtime_context_payload=build_generic_runtime_context(request),
    )
    return answer, ScenicAreaDetection()


def build_generic_runtime_context(request: AgentChatRequestDTO) -> dict:
    return build_base_runtime_context(request, adapter_code=get_agent_service_metadata().get("adapter_code"))


def build_generic_chat_context(request: AgentChatRequestDTO) -> str:
    return build_base_chat_context(request)


build_chat_context = build_generic_chat_context

__all__ = [
    "build_chat_context",
    "build_generic_chat_context",
    "build_generic_runtime_context",
    "generate_chat_response",
    "generate_generic_chat_response",
]
