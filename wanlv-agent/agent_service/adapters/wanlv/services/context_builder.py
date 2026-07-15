from agent_service.core.chat import build_basic_user_context_lines, build_user_profile_context_lines
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO
from pojo.entity.scenic_area_detection import ScenicAreaDetection


def build_runtime_context(request: AgentChatRequestDTO, detection: ScenicAreaDetection) -> dict:
    tourism = (request.context_json or {}).get("tourism") or {}
    scenic_area_name = request.scenic_area_name or detection.scenic_area_name
    context = {
        "adapter_code": "wanlv",
        "domain": "tourism",
        "session_type": tourism.get("session_type") or detection.session_type_suggestion,
        "scenic_area_id": tourism.get("scenic_area_id") or request.scenic_area_id or detection.scenic_area_id,
        "scenic_area_name": scenic_area_name,
    }
    if tourism.get("retrieval_prefix") or scenic_area_name:
        context["retrieval_prefix"] = tourism.get("retrieval_prefix") or scenic_area_name
    return {key: value for key, value in context.items() if value is not None}


def build_chat_context(request: AgentChatRequestDTO, detection: ScenicAreaDetection) -> str:
    context_lines = build_basic_user_context_lines(request)
    context_lines.extend(_build_scenic_context_lines(request=request, detection=detection))
    context_lines.extend(build_user_profile_context_lines(request))
    return "\n".join(context_lines)


def _build_scenic_context_lines(request: AgentChatRequestDTO, detection: ScenicAreaDetection) -> list[str]:
    tourism_note = ((request.context_json or {}).get("tourism") or {}).get("tourism_context_note")
    if tourism_note:
        return [str(tourism_note)]
    return []
