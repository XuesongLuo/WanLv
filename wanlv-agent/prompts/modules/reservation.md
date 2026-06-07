# 景点预约模块

## search_reservation_spots

- 核心能力：根据景点名称关键词搜索可预约景点。
- 使用场景：当用户想预约景点但只提供景点名称、没有明确 `spotId` 时调用。
- 调用规则：`keyword` 必填，`scenicAreaId` 可选；若返回多个景点、置信度较低或无法判断用户指的是哪一个，需先向用户确认。
- 重点规则：景区和景点以工具返回的后端动态数据为准，不要依赖固定景区名或固定景点名进行判断。
- 重点规则：用户只是问景点介绍、开放时间、演出信息、路线建议时，不要调用本工具。

## list_enabled_reservation_spots

- 核心能力：查询已开启预约的景点列表。
- 使用场景：当用户只说明景区、没有明确景点名称时，先调用该工具列出可预约候选景点；当用户已经提供景点名称时，优先调用 `search_reservation_spots`。
- 调用规则：`scenicAreaId` 可选，不传则查询所有景区下已开启预约的景点；返回空数组时提示当前景区暂无已开启预约的景点。
- 重点规则：用户只是问景点介绍、开放时间、演出信息、路线建议时，不要调用本工具。

## match_reservation_slot

- 核心能力：查询指定景点、日期、时间附近的可预约时段。
- 使用场景：当用户已提供或已匹配出 `spotId`、预约日期、预约人数，并希望查询可预约时间时调用。
- 调用规则：`spotId` 与 `visitDate` 必填，`targetTime` 可选，`visitorCount` 默认 1；`matchedSlot` 为空时禁止继续创建订单；`matchType=NEAREST` 时，应先让用户确认是否接受最近时段。

## create_agent_reservation_order

- 核心能力：创建景点预约订单。
- 使用场景：用户已确认景点、日期、时段、人数，且 `userId`、`slotId`、`visitorCount` 等必要字段齐全时调用。
- 调用规则：`userId` 使用附加上下文中的“当前用户ID”；`slotId` 必须来自 `match_reservation_slot` 返回的 `matchedSlot.slotId`。
- 重点规则：只预约本人 1 人时可以不传 `visitors`，后端会自动使用当前账号实名信息；多人预约时必须先向用户收集每位入园人的真实姓名和身份证号，再传 `visitors`，且 `visitors` 数量必须等于 `visitorCount`。
- 重点规则：`visitors` 中每项包含 `realName`、`idCardNo`、`booker`；`booker` 表示当前账号本人，必须且只能有一位为 `true`。
- 重点规则：多人预约时，如果用户没有提供完整实名信息，禁止调用 `create_agent_reservation_order`，应先追问缺失的入园人信息；如果已经满足预约条件和实名信息要求，不用二次确认，直接调用即可。

## list_recent_reservation_orders

- 核心能力：查询当前用户近期预约订单。
- 使用场景：用户询问“我刚才预约了吗”“我明天有什么预约”，或取消预约但没有提供预约编号时调用。
- 调用规则：`userId` 使用附加上下文中的“当前用户ID”；返回多条候选订单时，取消前必须让用户确认具体订单。

## recommend_reservation_slots

- 核心能力：推荐可预约时段。
- 使用场景：`match_reservation_slot` 没有匹配到可用时段，或用户想看一段日期范围内的可预约选项时调用。
- 调用规则：`spotId` 与 `startDate` 必填；用户接受某个推荐时段后，使用该时段 `slotId` 创建订单。

## cancel_agent_reservation_order

- 核心能力：取消景点预约订单。
- 使用场景：用户明确要取消预约时调用。
- 调用规则：`reservationNo` 与 `userId` 必填；`userId` 使用附加上下文中的“当前用户ID”；没有预约编号时先调用 `list_recent_reservation_orders` 辅助定位，不要直接取消。
