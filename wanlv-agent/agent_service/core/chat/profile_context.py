USER_PROFILE_FIELDS = (
    ("interestTags", "兴趣标签"),
    ("focusTopics", "高频关注主题"),
    ("serviceNeeds", "服务需求"),
    ("knowledgeGaps", "可能需要追问确认的信息"),
    ("travelStyle", "出游风格"),
    ("activityLevel", "活跃度"),
    ("sentimentTendency", "情绪倾向"),
)


def build_user_profile_context(user_profile: dict | None) -> list[str]:
    """Build prompt-safe profile hints for the current turn."""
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
