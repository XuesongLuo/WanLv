from agent.react_agent import ReactAgent
from pojo.dto.agent_chat_request_dto import AgentChatRequestDTO
from pojo.entity.scenic_area_detection import ScenicAreaDetection
from service.scenic_area_service import detect_scenic_area
from utils.agent_chat_store import AgentChatStore


USER_PROFILE_FIELDS = (
    ("interestTags", "兴趣标签"),
    ("focusTopics", "高频关注主题"),
    ("serviceNeeds", "服务需求"),
    ("knowledgeGaps", "可能需要追问确认的信息"),
    ("travelStyle", "出游风格"),
    ("activityLevel", "活跃度"),
    ("sentimentTendency", "情绪倾向"),
)


def generate_chat_response(agent: ReactAgent, request: AgentChatRequestDTO) -> tuple[str, ScenicAreaDetection]:
    """调用问答能力并返回景区建议。"""
    actual_query = request.voice_text.strip() if request.voice_text and request.voice_text.strip() else request.query.strip()
    detection = detect_scenic_area(query=actual_query, scenic_area_id=request.scenic_area_id)
    context_note = build_chat_context(request=request, detection=detection)
    answer = agent.execute_invoke(
        actual_query,
        request.session_id,
        context_note=context_note,
        user_id=request.user_id,
        report_date=request.report_date,
        scenic_area_id=request.scenic_area_id,
        scenic_area_name=request.scenic_area_name,
        session_type=detection.session_type_suggestion,
        user_name=request.user_name,
        user_nickname=request.user_nickname,
        age=request.age,
        gender=request.gender,
        message_type=request.message_type,
    )
    return answer, detection


def build_chat_context(request: AgentChatRequestDTO, detection: ScenicAreaDetection) -> str:
    """Build extra context for the agent without changing backend business ownership."""
    context_lines = [
        f"当前用户ID：{request.user_id}",
        f"当前用户名称：{request.user_name}",
        f"当前会话ID：{request.session_id}",
    ]

    if request.scenic_area_id is not None:
        if request.scenic_area_name:
            context_lines.append(f"当前已绑定景区：{request.scenic_area_name}（ID={request.scenic_area_id}）。")
        else:
            context_lines.append(f"当前已绑定景区ID：{request.scenic_area_id}。")
        context_lines.append("本轮回答默认围绕当前已绑定景区展开，不要把问题理解成全局泛问，也不要主动切换到其他景区。")
        context_lines.append("如果用户问“怎么玩、怎么安排、两小时怎么逛、路线怎么走”等省略景区主语的问题，默认指当前已绑定景区。")
    elif detection.scenic_area_name and not detection.need_scenic_area_confirm:
        context_lines.append(
            f"当前问题高度疑似与“{detection.scenic_area_name}”相关，请优先围绕该景区给出咨询与建议，但保持建议语气。"
        )
    else:
        context_lines.append("当前属于全景区咨询模式，请先给出通用建议；如需具体景区信息，可以提醒用户进一步确认。")

    if request.user_nickname:
        context_lines.append(f"用户昵称：{request.user_nickname}")
    if request.age is not None:
        context_lines.append(f"用户年龄：{request.age}")
    if request.gender:
        context_lines.append(f"用户性别：{request.gender}")

    user_profile = request.user_profile or AgentChatStore().get_user_profile(request.user_id)
    context_lines.extend(build_user_profile_context(user_profile))

    return "\n".join(context_lines)


def build_user_profile_context(user_profile: dict | None) -> list[str]:
    """构建用户画像信息提示词。"""
    if not isinstance(user_profile, dict) or not user_profile:
        return []

    profile_lines = []
    for field_name, field_label in USER_PROFILE_FIELDS:
        value_text = format_profile_value(user_profile.get(field_name))
        if value_text:
            profile_lines.append(f"- {field_label}：{value_text}")

    if not profile_lines:
        return []

    return [
        "用户偏好画像（仅作为本轮个性化参考，不要向用户展示字段名或完整画像，回答时也不要提及画像等字眼，可以说成：个性化推荐）：",
        *profile_lines,
        "回答时可以自然结合这些偏好做个性化建议，但必须优先服从用户当前明确表达的需求。",
        "如果存在知识缺口，只能把它当作可能需要补充确认的信息，不要当作既定事实。",
    ]


def format_profile_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "、".join(str(item).strip() for item in value if str(item).strip())
    value_text = str(value).strip()
    if value_text.lower() in {"", "none", "null"}:
        return ""
    return value_text
