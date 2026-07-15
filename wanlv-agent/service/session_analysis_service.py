import json
from collections import Counter

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from model.factory import chat_mod
from agent_service.adapters.registry import get_adapter_attr
from pojo.dto.agent_session_analysis_request_dto import AgentSessionAnalysisRequestDTO
from pojo.vo.agent_session_analysis_vo import AgentSessionAnalysisVO
from utils.config_handler import get_agent_service_metadata
from utils.logger_handler import logger
from utils.prompt_loader import load_session_analysis_prompt


TOPIC_TICKET = "门票优惠"
TOPIC_ROUTE = "路线规划"
TOPIC_OPENING = "开放时间"
TOPIC_TRAFFIC = "交通出行"
TOPIC_FOOD = "餐饮休息"
TOPIC_SHOW = "演艺活动"
TOPIC_SERVICE = "人群服务"

TOPIC_KEYWORDS = {
    TOPIC_TICKET: ["门票", "票价", "价格", "优惠", "预约", "购票"],
    TOPIC_ROUTE: ["路线", "行程", "怎么走", "安排", "攻略", "游玩顺序"],
    TOPIC_OPENING: ["开放", "营业", "几点", "时间", "闭园"],
    TOPIC_TRAFFIC: ["停车", "交通", "地铁", "公交", "自驾", "打车"],
    TOPIC_FOOD: ["吃饭", "餐厅", "美食", "休息", "咖啡", "素食"],
    TOPIC_SHOW: ["表演", "演出", "灯光秀", "活动", "巡游"],
    TOPIC_SERVICE: ["老人", "孩子", "亲子", "轮椅", "无障碍", "婴儿车"],
}

POSITIVE_WORDS = [
    "喜欢",
    "满意",
    "不错",
    "方便",
    "推荐",
    "期待",
    "值得",
    "开心",
]
NEGATIVE_WORDS = [
    "失望",
    "麻烦",
    "不方便",
    "排队",
    "拥挤",
    "累",
    "不好",
    "担心",
    "困惑",
]


class AISessionAnalysisPayload(BaseModel):
    summary: str = Field(description="会话摘要")
    overall_sentiment: str = Field(description="情绪标签，只能是 positive、neutral、negative")
    sentiment_score: float = Field(description="0 到 100 的情绪分值")
    focus_topics: list[str] = Field(default_factory=list, description="核心关注主题")
    interest_tags: list[str] = Field(default_factory=list, description="用于用户画像的标签")
    service_suggestions: list[str] = Field(default_factory=list, description="后续服务建议")
    knowledge_gap_points: list[str] = Field(default_factory=list, description="当前缺失的重要信息")


def build_session_analysis(request: AgentSessionAnalysisRequestDTO) -> AgentSessionAnalysisVO:
    """构建会话分析结果，优先使用 AI 结构化分析，失败时退回规则分析。"""
    fallback_analysis, cleaned_messages, user_messages, assistant_messages = build_rule_based_session_analysis(request)

    if not cleaned_messages or not user_messages:
        return fallback_analysis

    try:
        ai_analysis = invoke_ai_session_analysis(
            request=request,
            fallback_analysis=fallback_analysis,
            cleaned_messages=cleaned_messages,
            user_messages=user_messages,
        )
        return normalize_ai_analysis(ai_analysis=ai_analysis, fallback_analysis=fallback_analysis)
    except Exception:
        logger.exception("AI 会话分析失败，回退规则分析，session_id=%s", request.session_id)
        return fallback_analysis


def build_rule_based_session_analysis(
    request: AgentSessionAnalysisRequestDTO,
) -> tuple[AgentSessionAnalysisVO, list[dict[str, str]], list[str], list[str]]:
    cleaned_messages = collect_cleaned_messages(request)
    user_messages = [message["content"] for message in cleaned_messages if message["role"] == "user"]
    assistant_messages = [message["content"] for message in cleaned_messages if message["role"] == "assistant"]
    combined_text = "\n".join(user_messages)

    focus_topics = extract_focus_topics(user_messages)
    interest_tags = extract_interest_tags(request=request, focus_topics=focus_topics, user_messages=user_messages)
    overall_sentiment, sentiment_score = analyze_sentiment(combined_text)
    service_suggestions = build_service_suggestions(request=request, focus_topics=focus_topics)
    knowledge_gap_points = build_knowledge_gap_points(
        request=request,
        focus_topics=focus_topics,
        user_messages=user_messages,
    )
    summary = build_summary(
        request=request,
        user_messages=user_messages,
        assistant_messages=assistant_messages,
        focus_topics=focus_topics,
    )

    return (
        AgentSessionAnalysisVO(
            summary=summary,
            overall_sentiment=overall_sentiment,
            sentiment_score=sentiment_score,
            focus_topics=focus_topics,
            interest_tags=interest_tags,
            service_suggestions=service_suggestions,
            knowledge_gap_points=knowledge_gap_points,
        ),
        cleaned_messages,
        user_messages,
        assistant_messages,
    )


def invoke_ai_session_analysis(
    request: AgentSessionAnalysisRequestDTO,
    fallback_analysis: AgentSessionAnalysisVO,
    cleaned_messages: list[dict[str, str]],
    user_messages: list[str],
) -> AISessionAnalysisPayload:
    # DeepSeek 的 OpenAI 兼容接口当前不支持默认的 json_schema response_format，
    # 这里改用 function_calling 以提升兼容性。
    structured_model = chat_mod.with_structured_output(
        AISessionAnalysisPayload,
        method="function_calling",
    )
    prompt = build_session_analysis_input(
        request=request,
        fallback_analysis=fallback_analysis,
        cleaned_messages=cleaned_messages,
        user_messages=user_messages,
    )
    result = structured_model.invoke(
        [
            SystemMessage(content=load_session_analysis_prompt()),
            HumanMessage(content=prompt),
        ]
    )
    return ensure_ai_analysis_payload(result)


def build_session_analysis_input(
    request: AgentSessionAnalysisRequestDTO,
    fallback_analysis: AgentSessionAnalysisVO,
    cleaned_messages: list[dict[str, str]],
    user_messages: list[str],
) -> str:
    combined_user_text = "\n".join(user_messages)
    payload = {
        "request_meta": {
            "user_id": request.user_id,
            "report_date": request.report_date,
            "session_id": request.session_id,
            "session_type": request.session_type,
            "bound_scenic_area_id": request.scenic_area_id,
        },
        "deterministic_signals": {
            "inferred_scenic_name": infer_analysis_subject_name(combined_user_text),
            "rule_focus_topics": fallback_analysis.focus_topics,
            "rule_interest_tags": fallback_analysis.interest_tags,
            "rule_service_suggestions": fallback_analysis.service_suggestions,
            "rule_knowledge_gap_points": fallback_analysis.knowledge_gap_points,
            "rule_sentiment": fallback_analysis.overall_sentiment,
            "rule_sentiment_score": fallback_analysis.sentiment_score,
        },
        "messages": cleaned_messages,
    }
    return (
        "请基于以下会话与辅助信号，输出结构化分析结果。\n"
        "如果规则信号与会话语义冲突，请以会话语义为准。\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def normalize_ai_analysis(
    ai_analysis: AISessionAnalysisPayload,
    fallback_analysis: AgentSessionAnalysisVO,
) -> AgentSessionAnalysisVO:
    if ai_analysis is None:
        return fallback_analysis

    normalized_sentiment = normalize_sentiment(ai_analysis.overall_sentiment, fallback_analysis.overall_sentiment)

    return AgentSessionAnalysisVO(
        summary=normalize_text(ai_analysis.summary, fallback_analysis.summary, max_length=220),
        overall_sentiment=normalized_sentiment,
        sentiment_score=normalize_sentiment_score(
            ai_analysis.sentiment_score,
            fallback_score=fallback_analysis.sentiment_score,
            sentiment=normalized_sentiment,
        ),
        focus_topics=normalize_list(
            ai_analysis.focus_topics,
            fallback_analysis.focus_topics,
            limit=4,
            item_max_length=16,
        ),
        interest_tags=normalize_list(
            ai_analysis.interest_tags,
            fallback_analysis.interest_tags,
            limit=5,
            item_max_length=18,
        ),
        service_suggestions=normalize_list(
            ai_analysis.service_suggestions,
            fallback_analysis.service_suggestions,
            limit=4,
            item_max_length=80,
        ),
        knowledge_gap_points=normalize_list(
            ai_analysis.knowledge_gap_points,
            fallback_analysis.knowledge_gap_points,
            limit=4,
            item_max_length=80,
        ),
    )


def normalize_sentiment(value: str, fallback: str) -> str:
    sentiment = (value or "").strip().lower()
    mapping = {
        "positive": "positive",
        "neutral": "neutral",
        "negative": "negative",
        "积极": "positive",
        "中性": "neutral",
        "消极": "negative",
        "负面": "negative",
        "正面": "positive",
    }
    return mapping.get(sentiment, fallback)


def normalize_sentiment_score(score: float, fallback_score: float, sentiment: str) -> float:
    try:
        normalized_score = max(0.0, min(100.0, float(score)))
    except (TypeError, ValueError):
        return fallback_score

    if sentiment == "positive":
        return max(normalized_score, 60.0)
    if sentiment == "negative":
        return min(normalized_score, 45.0)
    return normalized_score


def normalize_text(value: str, fallback: str, max_length: int) -> str:
    text = (value or "").strip()
    if not text:
        return fallback
    return text[:max_length]


def normalize_list(
    values: list[str],
    fallback_values: list[str],
    limit: int,
    item_max_length: int,
) -> list[str]:
    normalized = []
    for value in values or []:
        item = " ".join(str(value).split()).strip("，,。；; ")
        if not item:
            continue
        item = item[:item_max_length]
        if item not in normalized:
            normalized.append(item)
        if len(normalized) >= limit:
            break

    if normalized:
        return normalized
    return fallback_values[:limit]


def ensure_ai_analysis_payload(result: object) -> AISessionAnalysisPayload:
    if result is None:
        raise ValueError("AI 会话分析未返回结构化结果")

    if isinstance(result, AISessionAnalysisPayload):
        return result

    if isinstance(result, dict):
        return AISessionAnalysisPayload.model_validate(result)

    if hasattr(result, "model_dump"):
        return AISessionAnalysisPayload.model_validate(result.model_dump())

    raise TypeError(f"无法识别的 AI 会话分析结果类型: {type(result).__name__}")


def collect_cleaned_messages(request: AgentSessionAnalysisRequestDTO) -> list[dict[str, str]]:
    cleaned_messages = []
    for message in request.messages:
        role = (message.role or "").strip().lower()
        content = (message.content or "").strip()
        if not content:
            continue
        if role not in {"user", "assistant", "system"}:
            role = "user"
        cleaned_messages.append({"role": role, "content": content})
    return cleaned_messages


def build_summary(
    request: AgentSessionAnalysisRequestDTO,
    user_messages: list[str],
    assistant_messages: list[str],
    focus_topics: list[str],
) -> str:
    scenic_text = "未明确具体景区"
    if request.scenic_area_id is not None:
        scenic_text = f"已绑定景区ID={request.scenic_area_id}"
    else:
        inferred_name = infer_analysis_subject_name("\n".join(user_messages))
        if inferred_name:
            scenic_text = f"疑似关注景区为{inferred_name}"

    if user_messages:
        latest_messages = "；".join(user_messages[-3:])
        topic_text = "、".join(focus_topics) if focus_topics else "通用咨询"
        return (
            f"本次会话共收到{len(user_messages)}条用户消息，"
            f"会话类型为{request.session_type}，{scenic_text}。"
            f"用户主要关注{topic_text}，近期问题包括：{latest_messages[:180]}"
        )

    if assistant_messages:
        return (
            f"本次会话缺少有效用户输入，"
            f"仅提取到{len(assistant_messages)}条助手消息，"
            f"当前无法形成稳定用户画像，"
            f"最近一次回复摘要为：{assistant_messages[-1][:180]}"
        )

    return "当前会话没有可分析的有效消息内容，建议后端确认消息列表是否完整。"


def analyze_sentiment(text: str) -> tuple[str, float]:
    positive_hits = sum(text.count(word) for word in POSITIVE_WORDS)
    negative_hits = sum(text.count(word) for word in NEGATIVE_WORDS)

    if positive_hits > negative_hits:
        return "positive", min(100.0, 70.0 + (positive_hits - negative_hits) * 5)
    if negative_hits > positive_hits:
        return "negative", max(0.0, 40.0 - (negative_hits - positive_hits) * 6)
    return "neutral", 60.0 if text else 50.0


def extract_focus_topics(user_messages: list[str]) -> list[str]:
    topic_counter: Counter[str] = Counter()

    for message in user_messages:
        for topic, keywords in TOPIC_KEYWORDS.items():
            if any(keyword in message for keyword in keywords):
                topic_counter[topic] += 1

    if topic_counter:
        return [topic for topic, _ in topic_counter.most_common(4)]

    fallback_topics = []
    for message in user_messages[-3:]:
        short_message = message[:20].strip()
        if short_message and short_message not in fallback_topics:
            fallback_topics.append(short_message)
    return fallback_topics[:4]


def extract_interest_tags(
    request: AgentSessionAnalysisRequestDTO,
    focus_topics: list[str],
    user_messages: list[str],
) -> list[str]:
    tags = []
    combined_text = "\n".join(user_messages)

    if request.session_type == "SCENIC_SERVICE" or request.scenic_area_id is not None:
        tags.append("景区服务")
    else:
        tags.append("综合咨询")

    scenic_name = infer_analysis_subject_name(combined_text)
    if scenic_name:
        tags.append(scenic_name)

    if any(keyword in combined_text for keyword in ["老人", "长辈", "父母"]):
        tags.append("长者出游")
    if any(keyword in combined_text for keyword in ["孩子", "亲子", "宝宝"]):
        tags.append("亲子出游")
    if TOPIC_ROUTE in focus_topics:
        tags.append("行程规划")
    if TOPIC_SHOW in focus_topics:
        tags.append("活动体验")

    return list(dict.fromkeys(tags))[:5]


def build_service_suggestions(
    request: AgentSessionAnalysisRequestDTO,
    focus_topics: list[str],
) -> list[str]:
    suggestions = []

    if request.scenic_area_id is None and request.session_type == "CONSULTATION":
        suggestions.append(
            "可由后端继续引导用户确认目标景区，以便切换到更明确的景区服务模式。"
        )
    if TOPIC_ROUTE in focus_topics:
        suggestions.append(
            "可继续追问出行日期、停留时长和同行人群，生成更具体的游玩路线。"
        )
    if TOPIC_TICKET in focus_topics:
        suggestions.append(
            "可补充门票、预约和优惠政策说明，降低用户决策成本。"
        )
    if TOPIC_SERVICE in focus_topics:
        suggestions.append(
            "建议补充老人、儿童或无障碍服务细节，提升服务针对性。"
        )
    if TOPIC_SHOW in focus_topics:
        suggestions.append(
            "可结合演艺时间和夜游安排推荐更完整的行程。"
        )

    if not suggestions:
        suggestions.append(
            "可继续追问用户的出行时间、游玩偏好和关注问题，补全咨询上下文。"
        )

    return suggestions[:4]


def build_knowledge_gap_points(
    request: AgentSessionAnalysisRequestDTO,
    focus_topics: list[str],
    user_messages: list[str],
) -> list[str]:
    gaps = []
    combined_text = "\n".join(user_messages)

    if request.scenic_area_id is None and not infer_analysis_subject_name(combined_text):
        gaps.append("尚未确认具体景区，当前只能按综合咨询场景提供建议。")
    if TOPIC_ROUTE in focus_topics and not any(
        keyword in combined_text
        for keyword in ["上午", "下午", "一天", "半天", "日期", "明天"]
    ):
        gaps.append("缺少明确的出行日期或停留时长，路线建议颗粒度有限。")
    if TOPIC_SERVICE in focus_topics and not any(
        keyword in combined_text for keyword in ["老人", "孩子", "轮椅", "婴儿车"]
    ):
        gaps.append("尚未说明同行人群特征，特殊服务推荐可能不够精准。")
    if TOPIC_TICKET in focus_topics and not any(
        keyword in combined_text for keyword in ["学生", "老人", "儿童", "免票", "优惠"]
    ):
        gaps.append("缺少票种或人群身份信息，无法进一步判断适用优惠政策。")

    if not gaps:
        gaps.append("当前消息已覆盖基础咨询信息，后续可结合更具体场景继续补充。")

    return gaps[:4]


def infer_analysis_subject_name(text: str) -> str | None:
    adapter_code = get_agent_service_metadata().get("adapter_code")
    infer_subject = get_adapter_attr(adapter_code, "capabilities", "infer_analysis_subject_name")
    if callable(infer_subject):
        return infer_subject(text)
    return None
