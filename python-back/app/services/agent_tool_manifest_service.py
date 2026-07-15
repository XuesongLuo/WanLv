from __future__ import annotations

from copy import deepcopy
from typing import Any


_TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_reservation_spots",
        "description": "仅用于预约、可预约查询、预约时段匹配前的景点定位：根据景点名称关键词搜索可预约景点。普通景点介绍、开放时间、演出信息、路线咨询不要调用本工具，应使用rag_summarize。keyword必填，scenicAreaId可选。返回结果包含matchType和confidence，可用于判断匹配可信度。",
        "backend": {"method": "GET", "path": "/spots/search", "use_json_body": False},
        "parameter_schema": {"keyword": {"type": "string", "required": True, "required_message": "景点名称关键词不能为空"}, "scenicAreaId": {"type": "integer", "required": False}},
    },
    {
        "name": "list_enabled_reservation_spots",
        "description": "仅用于预约、可预约查询、预约下单前的候选景点枚举：查询已开启预约的景点列表。普通景点介绍、开放时间、演出信息、路线咨询不要调用本工具，应使用rag_summarize。scenicAreaId可选，不传则查询所有景区下已开启预约的景点；keyword可选，用于按景点名称进一步过滤。当用户只说明景区、没有明确景点名称时优先调用。返回后端JSON字符串。",
        "backend": {"method": "GET", "path": "/spots/enabled", "use_json_body": False},
        "parameter_schema": {"scenicAreaId": {"type": "integer", "required": False}, "keyword": {"type": "string", "required": False}},
    },
    {
        "name": "match_reservation_slot",
        "description": "查询指定日期和目标时间附近的可预约时段。spotId为景点ID，visitDate格式yyyy-MM-dd，targetTime格式HH:mm:ss可选，visitorCount为预约人数默认1。返回后端JSON字符串。",
        "backend": {"method": "GET", "path": "/slots/match", "use_json_body": False},
        "parameter_schema": {"spotId": {"type": "integer", "required": True, "required_message": "景点ID和预约日期不能为空", "min": 1, "min_message": "景点ID和预约日期不能为空"}, "visitDate": {"type": "string", "required": True, "format": "yyyy-MM-dd", "required_message": "景点ID和预约日期不能为空"}, "targetTime": {"type": "string", "required": False, "format": "HH:mm:ss"}, "visitorCount": {"type": "integer", "required": False, "default": 1, "min": 1, "min_message": "预约人数必须大于0"}},
    },
    {
        "name": "create_agent_reservation_order",
        "description": "创建景点预约订单。userId、slotId、visitorCount必填；slotId必须来自match_reservation_slot返回的matchedSlot.slotId；只预约本人1人时visitors可不传，后端自动使用当前账号实名信息；多人预约时visitors必填，每项包含realName、idCardNo、booker且只能一位booker=true；agentSessionCode、clientRequestId、remark可选。返回后端JSON字符串。",
        "backend": {"method": "POST", "path": "/orders", "use_json_body": True},
        "parameter_schema": {"userId": {"type": "integer", "required": True, "required_message": "用户ID和预约时段ID不能为空", "min": 1, "min_message": "用户ID和预约时段ID不能为空"}, "slotId": {"type": "integer", "required": True, "required_message": "用户ID和预约时段ID不能为空", "min": 1, "min_message": "用户ID和预约时段ID不能为空"}, "visitorCount": {"type": "integer", "required": True, "min": 1, "min_message": "预约人数必须大于0"}, "visitors": {"type": "array", "required": False, "requiredWhen": {"field": "visitorCount", "gt": 1}, "required_message": "多人预约必须填写每位入园人的身份信息", "lengthEqualsField": "visitorCount", "length_equals_message": "入园人数量必须与预约人数一致", "itemRequiredFields": ["realName", "idCardNo"], "item_required_message": "每位入园人的真实姓名和身份证号不能为空", "exactlyOneItemTrueField": "booker", "exactly_one_item_true_message": "入园人中必须且只能有一位当前账号本人"}, "agentSessionCode": {"type": "string", "required": False}, "clientRequestId": {"type": "string", "required": False}, "remark": {"type": "string", "required": False}},
    },
    {
        "name": "list_recent_reservation_orders",
        "description": "查询当前用户近期预约订单。userId必填；status可选；limit默认5。用于查看已有预约或取消预约前定位订单。",
        "backend": {"method": "GET", "path": "/orders/recent", "use_json_body": False},
        "parameter_schema": {"userId": {"type": "integer", "required": True, "required_message": "用户ID不能为空", "min": 1, "min_message": "用户ID不能为空"}, "status": {"type": "string", "required": False}, "limit": {"type": "integer", "required": False, "default": 5, "min": 1, "min_message": "返回数量必须大于0"}},
    },
    {
        "name": "recommend_reservation_slots",
        "description": "推荐可预约时段。spotId和startDate必填，days、targetTime、visitorCount、limit可选。常用于匹配不到可用时段时给用户备选方案。",
        "backend": {"method": "GET", "path": "/slots/recommend", "use_json_body": False},
        "parameter_schema": {"spotId": {"type": "integer", "required": True, "required_message": "景点ID和推荐起始日期不能为空", "min": 1, "min_message": "景点ID和推荐起始日期不能为空"}, "startDate": {"type": "string", "required": True, "format": "yyyy-MM-dd", "required_message": "景点ID和推荐起始日期不能为空"}, "days": {"type": "integer", "required": False, "default": 7, "min": 1, "min_message": "推荐查询天数必须大于0"}, "targetTime": {"type": "string", "required": False, "format": "HH:mm:ss"}, "visitorCount": {"type": "integer", "required": False, "default": 1, "min": 1, "min_message": "预约人数必须大于0"}, "limit": {"type": "integer", "required": False, "default": 5, "min": 1, "min_message": "返回数量必须大于0"}},
    },
    {
        "name": "cancel_agent_reservation_order",
        "description": "取消景点预约订单。reservationNo和userId必填，cancelReason可选。没有预约编号时应先查询近期预约并让用户确认。",
        "backend": {"method": "POST", "path": "/orders/{reservationNo}/cancel", "use_json_body": True},
        "parameter_schema": {"reservationNo": {"type": "string", "required": True, "required_message": "预约编号不能为空"}, "userId": {"type": "integer", "required": True, "required_message": "用户ID不能为空", "min": 1, "min_message": "用户ID不能为空"}, "cancelReason": {"type": "string", "required": False}},
    },
    {
        "name": "generate_agent_route_geo",
        "description": "用于用户需要生成并保存定制化游览路线轨迹时调用。userId必填，使用附加上下文中的当前用户ID；scenicName为景区名称，spotNames为已排好序的景点名称数组且至少2个；routeName可选；roadTypes可选如['WALK']；snapToleranceMeters默认可不传；fallbackStrategy只能为DIRECT_SEGMENT或FAIL。普通路线建议先用rag_summarize确定游玩顺序，确认最终顺序后再调用本工具保存路线轨迹。成功时后端仅返回data=true，不返回geojson、spots或warnings。",
        "backend": {"method": "POST", "path": "/routes/geo/generate", "use_json_body": True},
        "parameter_schema": {"userId": {"type": "integer", "required": True, "required_message": "用户ID不能为空", "min": 1, "min_message": "用户ID不能为空"}, "scenicName": {"type": "string", "required": True, "required_message": "景区名称不能为空"}, "spotNames": {"type": "array", "items": {"type": "string"}, "required": True, "minItems": 2, "min_items_message": "定制路线至少需要2个有效景点"}, "routeName": {"type": "string", "required": False}, "roadTypes": {"type": "array", "items": {"type": "string"}, "required": False}, "snapToleranceMeters": {"type": "number", "required": False, "min": 1, "min_message": "景点吸附容忍距离必须大于0"}, "fallbackStrategy": {"type": "string", "required": False, "enum": ["DIRECT_SEGMENT", "FAIL"], "enum_message": "兜底策略只能是DIRECT_SEGMENT或FAIL"}},
    },
]


class AgentToolManifestService:
    def get_manifest(self) -> dict[str, Any]:
        return {"provider": "python-back", "version": "2026-07-13", "tools": deepcopy(_TOOLS)}
