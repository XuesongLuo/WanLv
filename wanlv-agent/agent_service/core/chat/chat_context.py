from agent_service.core.chat.profile_context import build_user_profile_context
from agent_service.repositories.mysql import AgentChatStore
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO


def build_base_runtime_context(request: AgentChatRequestDTO, adapter_code: str | None = None) -> dict:
    context = {
        "adapter_code": adapter_code,
        "channel": request.channel,
    }
    return {key: value for key, value in context.items() if value is not None}


def build_basic_user_context_lines(request: AgentChatRequestDTO) -> list[str]:
    lines = [
        f"当前用户ID：{request.user_id}",
        f"当前用户名称：{request.user_name}",
        f"当前会话ID：{request.session_id}",
    ]
    if request.user_nickname:
        lines.append(f"用户昵称：{request.user_nickname}")
    if request.age is not None:
        lines.append(f"用户年龄：{request.age}")
    if request.gender:
        lines.append(f"用户性别：{request.gender}")
    return lines


def build_user_profile_context_lines(request: AgentChatRequestDTO) -> list[str]:
    user_profile = request.user_profile or AgentChatStore().get_user_profile(request.user_id)
    return build_user_profile_context(user_profile)


def build_base_chat_context_lines(request: AgentChatRequestDTO) -> list[str]:
    return [
        *build_basic_user_context_lines(request),
        *build_user_profile_context_lines(request),
    ]


def build_base_chat_context(request: AgentChatRequestDTO) -> str:
    return "\n".join(build_base_chat_context_lines(request))
