# Python Back + Agent Separation Blueprint

## Progress Status

本节只保留全局阶段状态；各阶段的已完成、验证、剩余事项统一记录在对应阶段小节下。

- [x] A2 current module migration inventory completed
- [x] B1 python-back scaffold completed
- [x] B2 base layering completed
- [x] C1 auth and user module first pass completed
- [x] C2 user profile and digital profile first pass completed
- [x] D1/D2 scenic/spot/map/route migration and parity validation completed
- [x] E1 reservation rules and slots migration completed
- [x] E2 reservation orders and admin dashboard migration completed
- [x] F2 session analysis core business handoff completed; advanced charts/export deferred
- [ ] G3 external tool manifest ownership completed; explicit tool/DTO wrappers remain to be generated dynamically
- [x] G4 knowledge content ownership migration completed
- [ ] G5 scenic detection/context ownership completed; compatibility routers and deployment config remain
- [x] H frontend cutover, chat E2E and additional write-flow validation completed
- [x] I1/I2 legacy Java and Agent compatibility cleanup completed

当前收尾基线（2026-07-13）：

- 主业务运行链路已切换为 `wanlv-web -> python-back -> agent-service`
- `wanlv-back` 已退出运行主链路，暂作为归档/对照实现保留
- 后续不再按初始迁移顺序重复实施，统一按第 13 节的收尾顺序推进
- 每完成一个收尾项，同时更新本文档与 `docs/current-module-migration-inventory.md`

## 1. 文档目的

这份文档不是概念介绍，而是后续改造时的唯一执行蓝图。

后续推进原则：

- 所有重构、迁移、删改，都优先以本文档为准
- 每完成一个阶段，就回到本文档更新状态
- 不同时进行“语言迁移”和“大范围业务改写”，除非本文档明确允许
- 任何新功能，如果会落在待废弃结构上，先暂停，先做边界调整

---

## 2. 最终目标

### 2.1 系统目标

将当前系统重构为两类后端：

1. `python-back`
   - 承担全部业务后端职责
   - 包含旅游业务、平台业务、用户业务、地图业务、预约业务、报表业务
   - 成为 `wanlv-web` 的主业务后端

2. `agent-service`
   - 承担通用 Agent 能力
   - 包含模型调用、会话编排、记忆、RAG 框架、tool calling 框架
   - 不再直接承载旅游领域规则

### 2.2 职责边界目标

最终边界必须满足：

- 旅游业务规则只存在于 `python-back`
- 旅游业务数据只由 `python-back` 持有和解释
- `agent-service` 不直接理解“景区/景点/预约/路线”这些业务概念
- `agent-service` 只通过通用协议调用外部工具或外部业务能力
- `wanlv-web` 主要只面对 `python-back`

### 2.3 当前改造方向

当前不是简单做 Java 到 Python 的翻译，而是同时完成两件事：

1. 将 `wanlv-back` 从 Java 迁移为 Python
2. 将当前 `wanlv-agent` 中的旅游耦合能力剥离回 `python-back`

这意味着我们最终要避免得到“只是换成 Python 的旧架构”。

---

## 3. 当前系统判断

### 3.1 当前状态结论

当前系统是“服务进程分开，但业务边界没有完全分开”。

现状大致如下：

- `wanlv-back`
  - Java 业务后端
  - 承载用户、地图、预约、报表等旅游业务
  - 同时作为 `wanlv-agent` 的调用入口与协调层

- `wanlv-agent`
  - Python Agent 服务
  - 已独立运行
  - 但内部仍内嵌了明显的旅游业务逻辑和旅游上下文逻辑

### 3.2 当前主要耦合点

当前 `wanlv-agent` 中仍存在这些旅游耦合：

- 默认工具注册直接包含旅游工具
- 存在景区识别逻辑
- 存在预约工具
- 存在路线工具
- 存在 `wanlv` 专属适配层
- 存在旅游知识库内容
- 存在旅游语义默认 prompt 和上下文拼装

因此，当前 `agent` 还不是通用 Agent，而是“带旅游实现的项目 Agent”。

---

## 4. 最终架构蓝图

### 4.1 目标结构

```text
WanLvSystem/
├─ agent-service/
│  ├─ core/
│  ├─ memory/
│  ├─ prompts/
│  ├─ rag/
│  ├─ tools/
│  │  ├─ registry.py
│  │  ├─ protocol.py
│  │  └─ builtin/
│  ├─ adapters/
│  │  └─ backend_gateway/
│  └─ api/
│
├─ python-back/
│  ├─ api/
│  ├─ domain/
│  │  ├─ auth/
│  │  ├─ user/
│  │  ├─ profile/
│  │  ├─ scenic/
│  │  ├─ spot/
│  │  ├─ map/
│  │  ├─ route/
│  │  ├─ reservation/
│  │  ├─ report/
│  │  └─ agent_integration/
│  ├─ services/
│  ├─ repositories/
│  ├─ schemas/
│  ├─ infra/
│  └─ integrations/
│
├─ wanlv-web/
└─ Wanlv-livetalking/
```

### 4.2 调用方向

最终调用方向应为：

- `wanlv-web -> python-back`
- `python-back -> agent-service`
- `agent-service -> python-back`（仅通过通用工具协议或业务能力接口）

### 4.3 约束

最终必须避免以下结构：

- `wanlv-web -> agent-service` 直接承担主要业务接口
- `agent-service` 直接拥有旅游数据库主数据解释权
- `agent-service` 内直接落旅游业务规则
- `agent-service` 中出现项目专属硬编码默认值

---

## 5. 模块归属表

本节用于定义“最终应该归谁负责”。

| 模块 | 当前位置 | 最终归属 | 说明 |
|---|---|---|---|
| 普通用户/管理员/认证 | `wanlv-back` | `python-back` | 标准业务后端 |
| JWT/权限/上下文解析 | `wanlv-back` | `python-back` | 平台能力 |
| 用户数字画像 | `wanlv-back` + `wanlv-agent` 读取 | `python-back` | 业务主数据归 back |
| 景区管理 | `wanlv-back` | `python-back` | 旅游核心域 |
| 景点管理 | `wanlv-back` | `python-back` | 旅游核心域 |
| 地图要素/GeoJSON | `wanlv-back` | `python-back` | 旅游核心域 |
| 官方路线/路线生成 | `wanlv-back` | `python-back` | 旅游业务规则 |
| Agent 个性化路线存储 | `wanlv-back` | `python-back` | 旅游业务结果 |
| 预约规则 | `wanlv-back` | `python-back` | 旅游交易域 |
| 预约时段 | `wanlv-back` | `python-back` | 旅游交易域 |
| 预约订单 | `wanlv-back` | `python-back` | 旅游交易域 |
| 预约运营大屏/统计 | `wanlv-back` | `python-back` | 业务聚合 |
| 景区知识库原始内容 | `wanlv-agent/data` | `python-back` | 内容资产归业务后端 |
| 会话记忆 | `wanlv-agent` | `agent-service` | Agent 核心能力 |
| Prompt 编排 | `wanlv-agent` | `agent-service` | Agent 核心能力 |
| Tool Calling 框架 | `wanlv-agent` | `agent-service` | Agent 核心能力 |
| Tool 注册机制 | `wanlv-agent` | `agent-service` | 需改造成可插拔 |
| 向量检索/RAG基础设施 | `wanlv-agent` | `agent-service` | 通用智能能力 |
| 景区识别逻辑 | `wanlv-agent` | `python-back` | 属于旅游业务识别 |
| 预约工具实现 | `wanlv-agent` | `python-back` | Agent 仅保留调用协议 |
| 路线工具实现 | `wanlv-agent` | `python-back` | Agent 仅保留调用协议 |
| `wanlv` 专属 adapter | `wanlv-agent` | 大部分迁回 `python-back` | Agent 中只保留最薄适配 |
| session analysis 编排 | 两边 | `agent-service` | 智能分析编排 |
| session analysis 业务解释与落库 | 两边 | `python-back` | 业务结果归 back |
| 前端 API 封装 | `wanlv-web/src/api` | `wanlv-web` | 保持前端调用层不动 |

---

## 6. Agent 最终保留范围

最终 `agent-service` 只应保留以下内容：

- 模型调用
- 会话管理
- memory
- prompt loader
- 通用上下文注入机制
- tool calling 框架
- 通用工具协议
- RAG 检索框架
- 通用 backend gateway
- 通用日志、监控、middleware

最终 `agent-service` 不应再保留以下内容：

- 景区识别规则
- 景区绑定业务主逻辑
- 预约工具业务实现
- 路线工具业务实现
- 旅游项目专属 prompt 绑定
- `wanlv-travel-assistant` 这类项目默认身份
- 固定旅游路径前缀
- 具体景区知识库内容

---

## 7. Python Back 最终保留范围

最终 `python-back` 应拥有以下职责：

- 用户
- 认证
- 权限
- 用户资料与用户画像
- 景区
- 景点
- 地图
- 路线
- 预约
- 报表
- 旅游知识库内容管理
- 旅游业务工具实现
- Agent 协同接口
- 对前端的统一业务 API

---

## 8. 迁移总原则

### 8.1 顺序原则

必须先做边界设计，再做语言迁移，再做彻底清理。

推荐顺序：

1. 先定义边界
2. 再建立 Python back 骨架
3. 再把 Java back 业务迁到 Python back
4. 再把 agent 中旅游能力剥离回 back
5. 最后再删除旧结构

### 8.2 风险控制原则

不要同时做这三件事：

- 改接口
- 改语言
- 改业务逻辑

每个阶段最多同时动两类变化，优先保证可回滚。

### 8.3 兼容原则

前端应尽量保持接口签名稳定。

如果不得不改接口：

- 先增加兼容层
- 前端最后切换
- 切换完成后再清理旧接口

### 8.4 清理原则

只有在新实现完成、联通、验证后，才允许删除旧实现。

---

## 9. 实施步骤与顺序

本节是后续推进的主清单。

## 阶段 A：冻结边界与建立迁移清单

### A1. 确认改造原则

目标：

- 明确 `python-back` 是唯一业务后端
- 明确 `agent-service` 是通用智能服务

动作：

- 将本文档作为执行基线
- 后续所有新改动都先判断落在哪一侧

完成标准：

- 团队对最终边界没有歧义

### A2. 盘点当前代码归属

目标：

- 对当前仓库中的模块做归属标记

动作：

- 标记哪些代码最终保留在 `agent-service`
- 标记哪些代码迁到 `python-back`
- 标记哪些代码在迁移后删除

完成标准：

- 形成清晰的模块搬迁视图

已完成：

- [x] current module migration inventory completed
- [x] 形成当前仓库模块归属与搬迁清单，见 `docs/current-module-migration-inventory.md`

### A3. 冻结高风险新增

目标：

- 避免在待拆区域持续长新代码

动作：

- 不再给 `wanlv-agent` 增加新的旅游业务实现
- 不再给 `wanlv-back` 增加大规模 Java-only 新模块

完成标准：

- 待迁区域趋于稳定

---

## 阶段 B：创建 Python Back 骨架

### B1. 新建 `python-back`

目标：

- 建立新的业务后端工程

动作：

- 创建项目目录
- 建立配置结构
- 建立启动入口
- 建立基础路由
- 建立数据库连接
- 建立统一异常处理

完成标准：

- `python-back` 可启动
- 有健康检查接口
- 可连通数据库

已完成：

- [x] python-back scaffold completed
- [x] 建立 FastAPI 应用入口、配置结构、基础路由、数据库连接与统一异常处理

### B2. 建立基础分层

目标：

- 确定 Python back 的内部结构稳定可扩展

动作：

- 定义 `api / domain / services / repositories / schemas / infra`
- 确定 DTO/VO/ORM/Repository 的组织方式

完成标准：

- 后续迁移可以直接按统一结构落位

已完成：

- [x] base layering completed
- [x] 建立 `api / domain / services / repositories / schemas / infra` 分层

---

## 阶段 C：迁移平台基础模块

### C1. 迁移认证与用户

迁移对象：

- 登录
- 注册
- 管理员
- 普通用户
- JWT
- 权限控制

原因：

- 依赖清晰
- 旅游耦合较少
- 是后续所有业务迁移的基础

完成标准：

- 前端可通过 `python-back` 登录
- 权限判断正常

已完成：

- [x] auth and user module first pass completed
- [x] 登录、管理员/普通用户、JWT 与权限上下文已完成第一轮迁移

### C2. 迁移用户画像/资料

迁移对象：

- 用户资料
- 用户数字画像
- Agent 读取画像所需接口

完成标准：

- `agent-service` 后续从 `python-back` 读取用户画像

已完成：

- [x] user profile and digital profile first pass completed
- [x] 用户资料与数字画像接口已完成第一轮迁移

---

## 阶段 D：迁移旅游基础数据模块

### D1. 迁移景区、景点、地图

迁移对象：

- 景区
- 景点
- Geo feature
- 地图初始化数据

原因：

- 这些是旅游业务主数据
- 后续路线和预约都依赖它们

完成标准：

- 地图业务基础查询可完全由 `python-back` 提供

已完成：

- [x] `GET /map/scenic-areas/page`
- [x] `GET /map/scenic-areas/{id}`
- [x] `POST /map/scenic-areas`
- [x] `PUT /map/scenic-areas`
- [x] `DELETE /map/scenic-areas/{id}`
- [x] `GET /map/spots/page`
- [x] `GET /map/spots/{id}`
- [x] `POST /map/spots`
- [x] `PUT /map/spots`
- [x] `DELETE /map/spots/{id}`
- [x] `GET /map/geo-features`
- [x] `POST /map/geo-features`
- [x] `PUT /map/geo-features`
- [x] `DELETE /map/geo-features/{id}`
- [x] `GET /map/init/{scenicAreaId}`
- [x] `GET /map/route-geos/route/{routeId}`
- [x] `POST /map/route-geos`
- [x] `PUT /map/route-geos`
- [x] `GET /map/routes/page`
- [x] `GET /map/routes/{id}`
- [x] `POST /map/routes`
- [x] `PUT /map/routes`
- [x] `DELETE /map/routes/{id}`
- [x] `POST /map/routes/{routeId}/geo/generate`
- [x] `GET /map/agent-route-geos/latest`
- [x] `POST /map/interaction-logs`

验证：

- [x] dependency installation completed
- [x] application object import succeeded
- [x] database connectivity check succeeded
- [x] `MapService.page_scenic_areas(...)` succeeded against real database
- [x] `MapService.page_routes(...)` succeeded against real database
- [x] `MapService.get_route_detail(...)` succeeded against real database
- [x] `MapService.generate_route_geo(..., saveAsVersion=False)` succeeded against real database
- [x] HTTP `GET /api/v1/health`
- [x] HTTP `GET /api/v1/ready`
- [x] HTTP `GET /api/v1/user/init`
- [x] HTTP `POST /api/v1/user/admin/login`
- [x] HTTP `GET /api/v1/map/scenic-areas/page`
- [x] HTTP `GET /api/v1/map/scenic-areas/{id}`
- [x] HTTP `GET /api/v1/map/geo-features`
- [x] HTTP `GET /api/v1/map/init/{scenicAreaId}`
- [x] HTTP `GET /api/v1/map/routes/page`
- [x] HTTP `GET /api/v1/map/routes/{id}`
- [x] HTTP `GET /api/v1/map/route-geos/route/{routeId}`
- [x] HTTP `POST /api/v1/map/routes/{routeId}/geo/generate`
- [x] HTTP `POST /api/v1/map/scenic-areas`
- [x] HTTP `PUT /api/v1/map/scenic-areas`
- [x] HTTP `DELETE /api/v1/map/scenic-areas/{id}`
- [x] HTTP `POST /api/v1/map/spots`
- [x] HTTP `PUT /api/v1/map/spots`
- [x] HTTP `DELETE /api/v1/map/spots/{id}`
- [x] HTTP `POST /api/v1/map/geo-features`
- [x] HTTP `PUT /api/v1/map/geo-features`
- [x] HTTP `DELETE /api/v1/map/geo-features/{id}`
- [x] HTTP `POST /api/v1/map/routes`
- [x] HTTP `PUT /api/v1/map/routes`
- [x] HTTP `DELETE /api/v1/map/routes/{id}`
- [x] HTTP `POST /api/v1/map/route-geos`
- [x] HTTP `PUT /api/v1/map/route-geos`

剩余：

- [x] route geo generation parity tuning against Java implementation details
  - 2026-07-13：补齐 `overwriteActive`、保存后路线距离回写、标准 GeoJSON properties 和坐标 6 位小数输出
  - 无落库代理验证调用顺序：禁用旧有效版本 -> 保存新版本 -> 回写 `tour_route.distance_meters`
- [x] full API-level runtime validation against real database
  - 真实数据库 `saveAsVersion=false` 生成成功，路线 9 返回 2 个景点、3190.52 米和有效道路轨迹
  - 管理端页面完成景区新增、编辑、删除闭环，测试记录已清理，浏览器控制台无 error/warn

### D2. 迁移路线与 Geo 相关能力

迁移对象：

- 路线管理
- 路线 Geo 生成
- Agent 个性化路线结果存储

完成标准：

- 所有路线相关逻辑由 `python-back` 承担

---

## 阶段 E：迁移预约交易模块

### E1. 迁移预约规则与时段

迁移对象：

- 预约规则
- 时段生成
- 时段维护

已完成：

- [x] `GET /reservation/spots/enabled`
- [x] `GET /reservation/slots`
- [x] `POST /reservation/admin/rules`
- [x] `PUT /reservation/admin/rules/{id}`
- [x] `PUT /reservation/admin/rules/{id}/status`
- [x] `GET /reservation/admin/rules`
- [x] `POST /reservation/admin/slots/generate`
- [x] `POST /reservation/admin/slots`
- [x] `PUT /reservation/admin/slots/{id}`
- [x] `GET /reservation/admin/slots`
- [x] reservation rule DTO / schema
- [x] reservation slot DTO / schema
- [x] reservation enabled spot query VO
- [x] reservation slots query VO
- [x] reservation slot generate result VO
- [x] rule create / update / enable-disable
- [x] rule pagination and scenic-spot filtering
- [x] slot generation by rule and date range
- [x] slot create / update
- [x] slot pagination
- [x] public available-slot query by spot and visit date
- [x] reservation-enabled spot query by scenic area and keyword
- [x] `wanlv-web/src/api/reservation.js` rule-and-slot related calls aligned with `python-back`
- [x] admin reservation workspace reads rules and slots from `python-back`
- [x] admin reservation workspace writes rules and slots through `python-back`
- [x] user reservation workspace loads scenic-enabled spots from `python-back`
- [x] user reservation workspace loads available slots from `python-back`

验证：

- [x] HTTP `GET /api/v1/reservation/spots/enabled`
- [x] HTTP `GET /api/v1/reservation/slots`
- [x] HTTP `GET /api/v1/reservation/admin/rules`
- [x] HTTP `GET /api/v1/reservation/admin/slots`
- [x] service `ReservationService.list_reservation_enabled_spots(...)` validated against real database
- [x] service `ReservationService.page_rules(...)` validated against real database
- [x] service `ReservationService.page_slots(...)` validated against real database
- [x] service `ReservationService.list_available_slots(...)` validated against real database
- [x] HTTP read interface validation
- [x] service-level validation against real database
- [x] HTTP admin write interface validation

剩余：

- [ ] decide whether to keep rule-slot generation semantics exactly matched with Java edge cases

完成标准：

- 预约基础能力在 `python-back` 上独立运行
- reservation rules can be maintained entirely through `python-back`
- reservation slots can be generated and queried entirely through `python-back`
- `wanlv-web/src/api/reservation.js` rule-and-slot related calls can point to `python-back`
- `E2` can start without depending on Java rule or slot logic

前端集成备注：

- `wanlv-web/.env.local` points local frontend API traffic to `http://127.0.0.1:8081/api/v1`
- `wanlv-web/src/views/reservation/ReservationWorkspace.vue` now lazy-loads `my orders` and `admin orders` only when their tabs are opened
- current page-level 404s outside `E1` come from not-yet-migrated endpoints such as `/reservation/admin/dashboard` and `/reservation/orders/my`

### E2. 迁移预约订单

迁移对象：

- 创建订单
- 取消订单
- 订单查询
- 入园确认
- Agent 相关预约上下文记录

目标：

- move reservation order and dashboard capabilities from Java `wanlv-back` into `python-back`
- make `python-back` the single owner of reservation order lifecycle and reservation dashboard aggregation
- prepare later agent-side reservation context migration without depending on Java order APIs

已完成：

- [x] `POST /reservation/orders`
- [x] `GET /reservation/orders/my`
- [x] `POST /reservation/orders/{reservationNo}/cancel`
- [x] `GET /reservation/admin/orders`
- [x] `POST /reservation/admin/orders/{reservationNo}/enter`
- [x] `GET /reservation/admin/dashboard`
- [x] reservation order DTO / schema
- [x] reservation visitor DTO / schema
- [x] reservation dashboard DTO / schema
- [x] order create with slot-capacity deduction
- [x] order idempotency by `clientRequestId`
- [x] visitor identity deduplication and active-order checks
- [x] my-orders pagination
- [x] admin-orders pagination
- [x] order cancel with slot-capacity rollback
- [x] order enter workflow
- [x] dashboard summary aggregation
- [x] dashboard source/status/trend/peak/live aggregation
- [x] browser-level validation for normal-user `dashboard?view=user-reservation-dashboard-screen`
- [x] confirmed `contactName` stores and reads correctly for ASCII payloads; earlier `???` sample is script-side encoding noise
- [x] `wanlv-web` production build includes `ReservationDashboardScreen` successfully

验证：

- [x] HTTP `POST /api/v1/reservation/orders`
- [x] HTTP `GET /api/v1/reservation/orders/my`
- [x] HTTP `POST /api/v1/reservation/orders/{reservationNo}/cancel`
- [x] HTTP `GET /api/v1/reservation/admin/orders`
- [x] HTTP `GET /api/v1/reservation/admin/dashboard`
- [x] HTTP `POST /api/v1/reservation/admin/orders/{reservationNo}/enter`
- [x] HTTP re-validation after restarting local MySQL: `/api/v1/ready`, admin login, `/reservation/admin/dashboard`, `/reservation/admin/orders`
- [x] HTTP create / query / cancel validation
- [x] HTTP admin orders validation
- [x] HTTP admin dashboard validation
- [x] HTTP enter-order validation with a fresh same-day confirmed order
- [x] frontend normal-user dashboard integration validation
- [x] frontend admin dashboard API/build validation
- [x] frontend admin dashboard integration validation

剩余：

- [x] frontend page-level validation for admin reservation dashboard screen against `python-back`
  - 2026-07-13：管理员登录后进入 `/dashboard`，核心指标、容量排行、来源/状态占比、热力态势、趋势、最新预约动态和高峰时段均成功渲染
  - 点击刷新后核心指标区域保持可见，浏览器控制台无 error/warn

完成标准：

- 前端和 Agent 都通过 `python-back` 访问预约能力
- reservation orders can be created, queried, cancelled, and entered entirely through `python-back`
- reservation dashboard data can be queried entirely through `python-back`
- `wanlv-web/src/api/reservation.js` order-and-dashboard related calls can point to `python-back`
- later agent reservation migration no longer depends on Java order APIs

---

## 阶段 F：迁移报表与聚合能力

### F1. 迁移运营大屏与统计

迁移对象：

- 预约大屏
- 统计报表
- 趋势图与聚合数据

完成标准：

- 大屏数据完全来自 `python-back`

### F2. 迁移 session analysis 的业务结果承接

迁移对象：

- 分析结果存储
- 业务解释
- 面向管理端的查询接口

已完成：

- [x] `python-back` 新增 `POST /api/v1/agent/session-analysis`
- [x] `python-back` 新增 `POST /api/v1/agent/session-analysis/daily`
- [x] `python-back` 新增 `POST /api/v1/agent/session-analysis/query`
- [x] 单用户分析保持 Java 当前行为：校验超级管理员与 `userId`，再透传 Agent `/session-analysis/trigger`
- [x] 查询分析结果开始由 `python-back` 作为统一业务入口，透传 Agent `/session-analysis/query` 并归一化返回字段
- [x] 日批量分析保持 Java 当前禁用行为：返回空批次统计
- [x] HTTP 验证：超级管理员登录后 `POST /api/v1/agent/session-analysis/daily` 返回 `code=200` 与空批次
- [x] HTTP 验证：`POST /api/v1/agent/session-analysis` 缺少 `userId` 返回 `code=400` / `userId不能为空`
- [x] 导入验证：`POST /api/v1/agent/session-analysis/query` 已注册到 FastAPI/OpenAPI
- [x] 服务层验证：Agent snake_case snapshot 响应可归一化为 camelCase 业务 VO
- [x] 真实 Agent 联调：`POST /api/v1/agent/session-analysis` 可触发 `wanlv-agent` 生成 snapshot 并返回分析结果
- [x] 真实 Agent 联调：`POST /api/v1/agent/session-analysis/query` 可读回 `hasSnapshot=true`、`contextVersion=1` 和分析详情
- [x] 真实 Agent 联调：缺失会话的 trigger/query 均返回 HTTP 404，并保留 `sessionId/reportDate/hasSnapshot` details
- [x] `wanlv-web` 新增 `querySessionAnalysisApi` 封装
- [x] 管理端日报页面接入 query 能力，支持按 `userId/reportDate/sessionId` 查看已有分析结果
- [x] 存储决策：Agent snapshot 作为事实源，`python-back` 维护业务查询/统计索引
- [x] `python-back` 新增 `session_analysis_report` 业务索引表自动初始化
- [x] trigger/query 成功后将分析摘要、情绪、标签和完整 JSON 沉淀到 `session_analysis_report`
- [x] `python-back` 新增 `GET /api/v1/agent/session-analysis/reports` 分页查询业务索引
- [x] `python-back` 新增 `GET /api/v1/agent/session-analysis/reports/{id}` 详情查询
- [x] `python-back` 新增 `GET /api/v1/agent/session-analysis/stats` 业务聚合统计
- [x] 管理端日报页面接入历史报告表格，可点击历史行回填结果
- [x] 管理端日报页面接入统计卡片与热门关注话题/兴趣标签
- [x] 前端验证：`npm run build` 成功
- [x] 落库验证：测试会话写入 `session_analysis_report`，可查到 `contextVersion=1/focusCount=3`
- [x] HTTP 验证：业务索引分页/详情接口可读取测试会话报告
- [x] HTTP 验证：业务统计接口可返回总数、情绪分布、热门话题/标签和趋势

剩余：

- [ ] 视需要补更复杂的运营图表和导出能力

验证样例：

- 测试会话：`codex_test_session_20260708_910001`
- 测试用户：`910001`
- 触发结果：`summary/overallSentiment/sentimentScore/focusTopics/interestTags/serviceSuggestions/knowledgeGapPoints`
- 查询结果：`sessionId/reportDate/tenantId/appCode/assistantCode/channel/endUserId/contextVersion/hasSnapshot/analysis`

完成标准：

- 分析结果的业务承接归 `python-back`

---

## 阶段 G：剥离 Agent 中的旅游耦合

这是本次改造最关键的阶段。

### G1. 改造 Tool Registry

目标：

- 不再默认注册旅游工具

动作：

- 将当前默认工具分为：
  - core builtin tools
  - external injected tools
- 旅游工具改为可选注入，而不是内置默认

重点文件：

- `wanlv-agent/agent_service/core/tools/registry.py`

完成标准：

- 不配置旅游工具时，Agent 仍可正常运行

已完成：

- [x] `registry.py` 拆分 `get_core_builtin_tools()`、`get_external_tools()`、`get_wanlv_tools()`
- [x] `wanlv` 预约/路线工具改为外部 toolkit，只有 `enabled_external_toolkits` 显式配置时才加载
- [x] `config/agent.yml` 为当前万旅项目显式启用 `enabled_external_toolkits: ["wanlv"]`
- [x] `rag_summarize` 改为懒加载 RAG service，避免导入 registry 时初始化模型/Chroma
- [x] `/service/capabilities` 返回 `tools.core_builtin` 与 `tools.enabled_external_toolkits`

验证：

- [x] 纯 registry import 不加载 `rag.rag_service`
- [x] 纯 registry import 不加载 `model.factory`
- [x] `get_external_tools([])` 不加载 `agent_service.adapters.wanlv.tools`
- [x] 配置空 `enabled_external_toolkits` 时 `get_default_tools()` 只返回 core builtin tools
- [x] 当前项目配置下 `get_default_tools()` 保持原 10 个工具
- [x] HTTP `/service/capabilities` 返回已启用 `wanlv` toolkit

### G2. 移除旅游上下文主导权

目标：

- 聊天主链路不再直接以旅游语义为核心

动作：

- 把景区识别逻辑移出 Agent 核心链路
- 把景区上下文拼装从核心聊天流程中剥离
- 改成外部可注入 context provider 或由 back 提供上下文

重点文件：

- `wanlv-agent/agent_service/adapters/wanlv/services/chat_capability_service.py`

完成标准：

- Agent 核心聊天流程不依赖 `scenic_area`

已完成：

- [x] `ReactAgent.execute_invoke()` 新增通用 `runtime_context_payload`
- [x] wanlv adapter 自行构建旅游上下文 `build_wanlv_runtime_context(...)`
- [x] `rag_summarize` 检索上下文改为优先读取通用 `retrieval_prefix`
- [x] `scenic_area_name` 仅作为旧调用兼容兜底，不再是核心 RAG 约定
- [x] `/service/capabilities` 返回 `context.runtime_context_provider=adapter`

验证：

- [x] `ReactAgent.execute_invoke` 签名包含 `runtime_context_payload`
- [x] wanlv adapter 可生成 `adapter_code/domain/session_type/retrieval_prefix` runtime context
- [x] RAG 构造检索 query 可通过 `retrieval_prefix` 添加前缀
- [x] HTTP `/service/capabilities` 返回 `retrieval_prefix_key=retrieval_prefix`

### G3. 迁出预约与路线工具实现

目标：

- 旅游工具实现回到 `python-back`

动作：

- `reservation_tools` 迁出或改成极薄代理
- `route_tools` 迁出或改成极薄代理
- 工具描述改成通用 tool protocol

重点文件：

- `wanlv-agent/agent_service/adapters/wanlv/tools/reservation_tools.py`
- `wanlv-agent/agent_service/adapters/wanlv/tools/route_tools.py`

完成标准：

- Agent 不再持有旅游工具的业务实现

已完成：

- [x] 新增 core 通用 `ExternalToolInvoker`
- [x] wanlv backend client 支持通用 `request_invocation(...)`
- [x] reservation tools 改为薄代理：工具函数只组装 DTO，调用统一 external invoker
- [x] route tools 改为薄代理：工具函数只组装 DTO，调用统一 external invoker
- [x] 工具错误输出统一为 `{"code": ..., "msg": ..., "data": null}`
- [x] `/service/capabilities` 返回 `tools.external_tool_protocol=http_backend_invocation`
- [x] 新增通用 `ExternalToolSpec` / `BackendInvocationSpec` / `BackendInvocation`
- [x] wanlv 预约/路线工具描述、参数 schema、后端路径与请求方式集中到 adapter manifest
- [x] reservation / route DTO 改为从 manifest 读取 invocation 元信息
- [x] `@tool` 描述改为从 manifest 读取，避免工具函数与声明清单维护两份描述
- [x] `agent_service.core.tools` 改为懒导出，避免导入 manifest 时加载 registry / builtin tools
- [x] `/service/capabilities` 返回 `tools.external_tool_manifest_provider=python-back`
- [x] `/service/capabilities` 返回当前启用 adapter manifest 工具名列表
- [x] 新增通用 `validate_tool_payload(...)`，支持 required、min、minItems、enum、requiredWhen、数组长度和数组元素字段校验
- [x] 预约/路线 DTO 的本地业务校验迁入 manifest schema，DTO 仅调用通用 manifest 校验器

验证：

- [x] reservation 工具本地校验错误通过 `ExternalToolInvoker` 返回统一 JSON
- [x] route 工具本地校验错误通过 `ExternalToolInvoker` 返回统一 JSON
- [x] 当前项目配置下工具列表仍保留预约/路线工具
- [x] HTTP `/service/capabilities` 暴露 external tool protocol
- [x] 纯 manifest import 不加载 `agent_service.core.tools.registry`
- [x] 纯 manifest import 不加载 `agent_service.core.tools.builtin_tools`
- [x] manifest 暴露 8 个 wanlv external tools
- [x] DTO `to_backend_invocation()` 可从 manifest 生成 method/path/body/operation
- [x] `wanlv-agent/.venv` 下工具描述与本地校验输出保持兼容
- [x] HTTP `/service/capabilities` 返回 `external_tool_manifest_provider` 与 8 个 manifest 工具名
- [x] Agent external manifest provider 增加 last-known-good 运行缓存，解除 python-back 启动顺序硬依赖
- [x] 无后端且无缓存时 Agent 可独立健康启动，外部工具降级为空；python-back 恢复后无需重启 Agent，capabilities 从 0 恢复为 8 个工具并写入缓存
- [x] 有缓存且 python-back 停止时，Agent 可独立启动并加载完整 8 个工具
- [x] manifest 驱动校验保持原主要错误文案：景点关键词、时段匹配、多人预约、推荐天数、路线景点数、fallback enum
- [x] 当前项目配置下 `get_default_tools()` 仍返回 10 个工具

剩余：

- [x] 将 adapter manifest 的最终来源从 Agent 本地文件切到 `python-back` 下发
  - `python-back` 新增 `GET /api/v1/agent/external-tools/manifest`，集中维护 8 个工具的描述、参数 schema 和 invocation 映射
  - Agent 新增通用远端 manifest provider；Wanlv manifest 文件仅保留兼容名称，不再保存旅游工具清单
  - HTTP capabilities 已验证 provider 为 `python-back` 且 8 个工具完整
- [x] 将预约幂等 ID 默认生成从 Agent DTO 迁入 `python-back` 订单服务
- [ ] 继续削薄 DTO 的参数归一化和显式 Python tool 签名；最终由通用 manifest 动态生成工具后删除兼容 wrappers

### G4. 迁出旅游知识内容

目标：

- 将内容资产从 Agent 中拿回业务侧

动作：

- 将景区知识库原始内容转移到 `python-back` 管理
- Agent 只保留检索能力，不保留业务内容所有权

已完成：

- [x] 盘点 Agent 知识内容：`wanlv-agent/data/*.txt` 是旅游内容资产，`rag/vector_store.py` 是通用检索基础设施
- [x] `python-back` 新增 `GET /api/v1/knowledge/documents` 只读知识文档接口
- [x] `python-back` 新增 `KnowledgeService`，先从可配置目录 `WANLV_KNOWLEDGE_DIR` 读取文本知识文档
- [x] Agent 新增 `rag/knowledge_sources.py`，抽象 `local_directory` 与 `backend` 两种 knowledge source provider
- [x] Agent `VectorStoreService.load_document()` 改为从 knowledge source provider 读取文档，不再直接扫描固定 `data_path`
- [x] Agent `config/chroma.yml` 新增 `knowledge_source` 配置，先兼容 `local_directory`，本轮已切到 `backend`
- [x] Agent `/service/capabilities` 新增 `knowledge.source_provider/local_fallback_path/train_target`
- [x] 修复 `listdir_with_allowed_type(...)` 在目录不存在时误返回扩展名列表的问题
- [x] 将现有 3 个 `wanlv-agent/data/*.txt` 知识文本复制到 `python-back/knowledge-data/`
- [x] Agent 默认 `knowledge_source.provider` 切到 `backend`
- [x] Agent backend knowledge source 增加 `fallback_provider=local_directory`，python-back 不可用时可回落本地目录
- [x] `python-back` 新增 `POST /api/v1/knowledge/documents`，由超级管理员保存/覆盖知识文档
- [x] `python-back` 新增 `DELETE /api/v1/knowledge/documents/{filename}`，由超级管理员删除知识文档
- [x] `python-back` 新增 `POST /api/v1/knowledge/train`，由超级管理员从业务后端触发 Agent 知识训练
- [x] `python-back` 知识文档管理增加安全文件名、允许类型、空内容校验
- [x] `python-back` 目录型知识文档删除增加 tombstone 兜底，物理删除失败时也不会继续暴露给 Agent
- [x] `python-back/.env.example` 新增 `WANLV_KNOWLEDGE_DIR` 与 `WANLV_KNOWLEDGE_ALLOWED_TYPES`
- [x] Agent `VectorStoreService` 增加进程内单例入口，`rag_summarize`、`/knowledge/train`、Streamlit 管理入口复用同一个 Chroma 连接
- [x] Agent `get_abs_path(...)` 支持绝对路径、`~` 与环境变量展开，便于将 Chroma runtime 产物迁出源码目录
- [x] Agent Chroma runtime 目录切到 `%TEMP%/WanLvSystem/chroma_db_backend_hf`，md5 账本切到 `%TEMP%/WanLvSystem/md5_backend...`，避开当前 Windows/D 盘目录下 Chroma Rust SQLite `disk I/O error`

验证：

- [x] `python-back` 路由注册包含 `/knowledge/documents`
- [x] HTTP `GET /api/v1/knowledge/documents` 返回 `source=python-back` 与文档列表结构
- [x] Agent `local_directory` provider 可读取当前 3 个本地知识文件
- [x] Agent `backend` provider 可连通 `python-back` 知识文档接口
- [x] 切换默认来源前，HTTP `/service/capabilities` 曾验证 `knowledge.source_provider=local_directory`
- [x] HTTP `GET /api/v1/knowledge/documents` 可从 `python-back/knowledge-data` 读取 3 份知识文档
- [x] Agent 默认 backend provider 可从 `python-back` 拉取 3 份知识文档
- [x] HTTP `/service/capabilities` 返回 `knowledge.source_provider=backend` 与 `fallback_provider=local_directory`
- [x] `KnowledgeService.save_document/delete_document` 服务层 smoke 验证通过，测试文件无残留
- [x] HTTP `POST /api/v1/knowledge/documents` 无登录返回 401，且不会创建文件
- [x] HTTP `POST /api/v1/knowledge/train` 无登录返回 401
- [x] HTTP `POST /api/v1/knowledge/documents` 超级管理员登录后可保存知识文档
- [x] HTTP `DELETE /api/v1/knowledge/documents/{filename}` 超级管理员登录后可删除知识文档
- [x] HTTP `POST /api/v1/knowledge/train` 超级管理员登录后可触发 Agent，并在 Agent 训练失败时返回 502 与原始错误详情
- [x] 修复 Chroma persist directory 后，HTTP `POST /api/v1/knowledge/train` 超级管理员登录后返回 200，Agent 返回 `知识库训练完成。`
- [x] 重复触发 `POST /api/v1/knowledge/train` 返回 200，验证训练入口可重复调用
- [x] 训练后 `%TEMP%/WanLvSystem/chroma_db_backend_hf/chroma.sqlite3` 与 `md5_backend_local_huggingface_baai_bge_small_zh_v1_5_512.text` 已生成
- [x] 验证后清理临时 smoke 文档，`python-back/knowledge-data` 保持 3 个正式知识文件

剩余：

- [x] 为 `python-back` 知识内容补正式持久化表结构和页面级管理能力
  - 新增 `knowledge_content_document` 表，避开旧 Java 时代已存在且结构不同的 `knowledge_document` 元数据表
  - 新增 `KnowledgeRepository`，文档列表、保存、软删除均以数据库为事实源
  - 现有 `python-back/knowledge-data` 3 份内容幂等导入数据库，API 响应协议保持兼容
- [x] 停止使用 Agent `/knowledge/upload` 作为主内容入口，前端/运维入口由 `python-back` 管理内容并触发训练
  - HTTP 保存、列表、删除 smoke 通过，删除后正式文档数量回到 3
  - `python-back -> Agent /knowledge/train` 在数据库知识源下返回 200
- [x] 为生产/部署环境明确 Agent Chroma runtime 目录配置策略，避免依赖开发机 `%TEMP%`
  - 新增 `WANLV_CHROMA_PERSIST_DIRECTORY` 与 `WANLV_CHROMA_MD5_STORE` 环境变量覆盖
  - `wanlv-agent/.env.example` 明确生产环境应使用源码目录外的持久化、可备份卷
- [x] 清理或归档 `wanlv-agent/data/*.txt` 本地 fallback 内容
  - Agent `fallback_provider` 已设为 `null`，重启后 capabilities 验证生效
  - 原 3 份本地副本已归档到 `wanlv-agent/archive/knowledge-data-legacy-20260713/`
  - 归档后再次触发数据库知识训练返回 200

完成标准：

- 景区知识库维护权归 `python-back`

### G5. 去除项目专属硬编码

目标：

- 让 `agent-service` 真正具备项目无关性

动作：

- 去掉固定 `wanlv` adapter 默认值
- 去掉项目专属 assistant 默认值
- 去掉固定业务路径前缀

已完成：

- [x] `utils/config_handler.py` 中性化 Agent metadata fallback：无配置时默认 `service_name=agent-service`、`adapter_code=None`、`default_assistant_code=None`、`default_channel=api`
- [x] `utils/config_handler.py` 中性化 supported features fallback：无配置时仅声明通用 `chat` 与 `knowledge-train`
- [x] `utils/config_handler.py` 去掉预约/路线 backend path 的代码级默认值，项目路径必须来自 `agent.yml`
- [x] `utils/runtime_context.py` 内部 ContextVar 名称从 `wanlv_agent_runtime_context` 改为中性 `agent_runtime_context`
- [x] `utils/config_handler.py` 支持通过 `AGENT_CONFIG_PATH` 选择 Agent 配置文件，并兼容旧 `WANLV_AGENT_CONFIG_PATH`
- [x] 新增 `config/agent.generic.yml` 作为通用 Agent 配置模板，默认不启用任何项目 adapter
- [x] 新增 `config/agent.wanlv.yml` 作为万旅部署配置模板，显式启用 `wanlv` adapter 与外部工具
- [x] `/service/capabilities` 的 `api_routes` 改为按 `supported_features` 动态声明，通用配置下不再暴露景区绑定/知识上传等项目或兼容路由
- [x] `/service/capabilities` 的 `request_context_headers` 改为按 adapter 动态声明，通用配置下不再暴露 `X-Agent-Scenic-Area-Id`
- [x] `service/agent_capability_service.py` 改为按 `adapter_code` 懒加载项目 chat adapter，通用配置走 generic chat flow
- [x] `service/agent_session_service.py` 改为按 feature 懒加载万旅 session adapter，通用配置启动时不主动导入 `agent_service.adapters.wanlv`
- [x] `api_server.py` 为 `knowledge-upload`、`knowledge-train`、`session-analysis`、`session-bind` 增加 feature gate，未启用时返回 404
- [x] 新增 `agent_service/core/chat/chat_context.py`，承载通用用户/session/profile 上下文与基础 runtime context 构建
- [x] `service/agent_capability_service.py` 的 generic chat flow 改为复用 core chat context helper
- [x] `agent_service/adapters/wanlv/services/chat_capability_service.py` 改为复用 core 基础上下文，只追加万旅景区语义和 tourism runtime context
- [x] `api_server.py` 拆为轻量入口，仅负责创建 FastAPI app、注册中间件和 include routers
- [x] 新增 `agent_service/api/core_routes.py`，承载 health、service meta/capabilities、chat、profile、clear-history
- [x] 新增 `agent_service/api/knowledge_routes.py`，承载知识上传/训练兼容路由，并将向量库依赖延迟到训练 endpoint 内加载
- [x] 新增 `agent_service/api/session_routes.py`，承载会话分析/景区绑定兼容路由，并将万旅 session adapter 延迟到 endpoint 内加载
- [x] 新增 `agent_service/api/runtime.py`，集中 Agent 单例、chat store、feature gate 与分析失败兜底
- [x] 新增 `agent_service/api/knowledge_upload_routes.py`，将旧 `/knowledge/upload` 与 `/knowledge/train` 分离
- [x] `api_server.py` 改为按 `supported_features` 挂载 routers：通用配置只挂载通用路由与 `/knowledge/train`，万旅配置才挂载旧上传、会话分析和景区绑定路由

验证：

- [x] `utils/config_handler.py`、`utils/runtime_context.py` 源码语法解析通过
- [x] 当前 `agent.yml` 项目配置下，metadata 仍返回 `adapter_code=wanlv`、`default_assistant_code=wanlv-travel-assistant`，8 个 manifest 工具仍可发现
- [x] 模拟空 `agent_conf` 时，metadata fallback 返回中性 Agent 信息，`enabled_external_toolkits=[]`，预约/路线 backend path 为 `None`
- [x] 显式 `AGENT_CONFIG_PATH=config/agent.generic.yml` 时，metadata 返回中性 Agent 信息，外部工具数量为 0
- [x] 显式 `AGENT_CONFIG_PATH=config/agent.wanlv.yml` 时，metadata 与当前万旅项目配置一致，8 个 manifest 工具可发现
- [x] 显式通用配置时，`api_routes` 仅声明通用路由和 `knowledge_train`，不包含 `session_scenic_bind`、`knowledge_upload`
- [x] 显式万旅配置时，`api_routes` 仍包含当前项目需要的会话分析、景区绑定、知识上传和训练路由
- [x] 显式通用配置下，仅导入 `service.agent_capability_service` 和 `service.agent_session_service` 不会加载 `agent_service.adapters.wanlv`
- [x] 显式通用配置下调用未启用的 `session-analysis` 服务会被 feature gate 拦截
- [x] 默认万旅配置重启 Agent 后，HTTP `/service/capabilities` 仍返回 8 个 manifest 工具、景区绑定和景区 header
- [x] 默认万旅配置重启 Agent 后，`python-back -> Agent /knowledge/train -> Chroma` 仍返回 200
- [x] generic chat context smoke 输出不包含景区提示，wanlv chat context smoke 输出保留景区绑定提示
- [x] 显式通用配置下，仅导入 generic chat 服务仍不会加载 `agent_service.adapters.wanlv`
- [x] 路由拆分后，FastAPI 路由表仍保留原 URL：`/chat`、`/knowledge/train`、`/session/scenic-area/bind` 等
- [x] 显式通用配置下，仅导入 `api_server.app` 不会加载 `agent_service.adapters.wanlv`，也不会初始化 `model.factory`
- [x] 默认万旅配置重启 Agent 后，HTTP `/service/capabilities` 仍返回 8 个 manifest 工具、景区绑定、知识上传和景区 header
- [x] 路由拆分后，`python-back -> Agent /knowledge/train -> Chroma` 仍返回 200
- [x] 显式通用配置下，FastAPI 路由表不再包含 `/knowledge/upload`、`/session-analysis/*`、`/session/scenic-area/bind`
- [x] 显式万旅配置下，FastAPI 路由表仍包含旧上传、会话分析、景区绑定等当前项目路由
- [x] `python-back` 新增 `AgentContextService`，基于正式景区表解析绑定景区和查询中明确提及的景区
- [x] python-back 在转发 `/agent/chat` 前构造 tourism context note、session type 与 retrieval prefix
- [x] Agent chat adapter 不再调用本地景区识别服务，也不再自行生成旅游提示；只消费 python-back 下发的显式上下文
- [x] 数据库 smoke 验证：`scenicAreaId=5` 与查询“测试景区3怎么玩”均解析为景区 5，并生成 `SCENIC_SERVICE` 上下文
- [x] `/service/capabilities` 返回 `context.runtime_context_provider=python-back`

剩余：

- [ ] 后续将本地实际运行的 `config/agent.yml` 视为部署态文件，必要时改为由环境变量选择 `agent.wanlv.yml`
- [ ] 后续将 `agent_service/api/session_routes.py` 和旧 `knowledge_upload_routes.py` 中项目/兼容路由迁到 adapter router 或 python-back
- [x] 将万旅景区识别与旅游上下文主导权迁回 `python-back`

完成标准：

- `agent-service` 可以被视作可复用服务

---

## 阶段 H：前端切换到 Python Back

### H1. 兼容旧接口

目标：

- 让前端尽量不大改

动作：

- 在 `python-back` 保持主要接口签名兼容
- 对不兼容字段做兼容映射

已完成：

- [x] 盘点 `wanlv-web/src/api/*.js` 与 `python-back` 实际路由兼容性
- [x] 确认用户、地图、预约、报告索引接口大部分已对齐 `python-back`
- [x] `python-back` 新增 `AgentGatewayService`，统一透传 Agent chat 与景区绑定兼容接口
- [x] `python-back` 新增 `POST /api/v1/agent/chat`，兼容前端 `agentChatApi(...)`
- [x] `python-back` 新增 `POST /api/v1/agent/session/scenic-area/bind`，兼容前端 `bindSessionScenicAreaApi(...)`
- [x] `python-back` 新增 `POST /api/v1/agent/session/bind`，作为通用 session binding 主入口
- [x] `python-back` 旧 `/agent/session/scenic-area/bind` 已改为内部转换到通用 `/session/bind`
- [x] `wanlv-web/src/api/chat.js` 新增 `bindSessionApi(...)` 调用 `/agent/session/bind`
- [x] `python-back` 为 Agent chat 增加 camelCase 前端请求到 snake_case Agent 请求的映射
- [x] `python-back` 为 Agent chat 增加 snake_case Agent 响应到 `answer/sessionId/detectedScenicAreaId` 等前端字段的归一化
- [x] `wanlv-web/src/api/knowledge.js` 从旧 `/knowledge/upload` 切到 `/knowledge/documents` 文本保存协议，并保留 `uploadKnowledgeFilesApi(...)` 方法名
- [x] `KnowledgeWorkspace.vue` 从 txt/pdf 上传入口改为 txt/md 文本知识文档保存入口
- [x] `KnowledgeWorkspace.vue` 训练入口继续调用 `python-back` `/knowledge/train`

验证：

- [x] `python-back` 语法校验通过：`report/schemas.py`、`agent_gateway_service.py`、`agent.py`
- [x] `python-back` 路由表包含 `/api/v1/agent/chat`、`/api/v1/agent/session/bind` 与 `/api/v1/agent/session/scenic-area/bind`
- [x] `POST /api/v1/agent/session/scenic-area/bind` 管理员登录后返回 200，并返回 `sessionId/scenicAreaId/scenicAreaConfirmed`
- [x] `AgentGatewayService.bind_session_scenic_area(...)` smoke 通过：旧方法实际向 Agent 新 `/session/bind` 发送 `binding_type=scenic_area`
- [x] 2026-07-12 运行验证：`python-back:8081`、`wanlv-agent:8000`、`wanlv-web:5173` 均可访问
- [x] 2026-07-12 运行验证：`POST /api/v1/agent/session/bind` 热身后返回 200，旧 `/agent/session/scenic-area/bind` 兼容入口返回 200
- [x] Agent chat 响应归一化 smoke 验证通过，可输出 `answer/sessionId/detectedScenicAreaId/detectedScenicAreaName`
- [x] `POST /api/v1/agent/chat` 已成功经 `python-back` 打到 Agent；当前端到端返回 500 的原因是 Agent 模型侧 `Connection error.`
- [x] `npm run build` 通过，`KnowledgeWorkspace` 与新 `knowledge.js` 可正常参与生产构建
- [x] `POST /api/v1/knowledge/documents` 管理员登录后可保存临时 `.md` 知识文档
- [x] `DELETE /api/v1/knowledge/documents/{filename}` 管理员登录后可删除临时 `.md` 知识文档

剩余：

- [x] Agent 模型服务可用后复测 `/api/v1/agent/chat` 端到端 200
  - 2026-07-13：发现并修复前端发送字段仍为 `content`、后端协议要求 `query` 的不一致
  - `python-back -> agent-service -> model` HTTP 请求返回 200
- [x] 页面级联调已在 H2 覆盖用户端入口和管理端主要页面

完成标准：

- `wanlv-web` 大部分 API 文件无需大改即可运行

### H2. 切换前端请求目标

目标：

- `wanlv-web` 主业务流量切到 `python-back`

动作：

- 修改网关或请求基址
- 联调用户、地图、预约、报表、聊天主链路

已完成：

- [x] `wanlv-web/.env` 默认 `VITE_API_BASE_URL` 已从 Java back `8080` 切到 `python-back` `http://127.0.0.1:8081/api/v1`
- [x] `wanlv-web/.env.local` 继续指向 `http://127.0.0.1:8081/api/v1`
- [x] `wanlv-web/README.md` 环境变量示例已同步为 `python-back` 默认地址
- [x] `wanlv-web/src/api` 用户、预约、地图、Agent、知识主要请求入口已对齐 `python-back` 路由
- [x] 前端 dev server 已用最新 `.env` 重启到 `http://127.0.0.1:5173`
- [x] 管理员 UI 登录可通过 `python-back` 完成，并进入预约运营大屏
- [x] 页面级联调已覆盖：预约运营大屏、地图业务控制台、预约管理、日报管理、知识库管理、管理员列表、普通用户列表
- [x] 普通用户页面级联调已覆盖：游客首页、导游地图、景点预约、智能问答入口
- [x] 清理前端联调噪音：路由守卫改为返回式写法，游客首页 `n-tag` 透明色改为 Naive UI 对象格式
- [x] 知识文档写入 smoke：临时 `.md` 文档可保存、列表可见、训练可触发、验证后可删除
- [x] 地图写入 smoke：`POST /api/v1/map/interaction-logs` 可写入 Codex 标记的交互日志

验证：

- [x] Vite `loadEnv('development', ...)` 可将默认 `VITE_API_BASE_URL` 展开为 `http://127.0.0.1:8081/api/v1`
- [x] `npm run build` 通过，前端可在切换默认请求目标后完成生产构建
- [x] `python-back` 主链路 smoke 返回 200：用户初始化、管理员分页、景区分页、可预约景点、预约看板、会话报告、会话统计、知识文档
- [x] 浏览器联调未发现主要页面加载 error
- [x] `POST /api/v1/knowledge/documents` 保存 `codex-h2-write-smoke.md` 后，知识文档列表总数从 3 增至 4
- [x] `POST /api/v1/knowledge/train` 返回 200，Agent 返回 `知识库训练完成。`
- [x] `DELETE /api/v1/knowledge/documents/codex-h2-write-smoke.md` 后，知识文档列表回到 3 个正式文档
- [x] `POST /api/v1/map/interaction-logs` 返回 200，并生成日志 id
- [x] 再次复测 `POST /api/v1/agent/chat`：请求可经 `python-back` 到达 Agent，当前 500 仍来自 Agent 模型侧 `Connection error.`

剩余：

- [x] Agent 模型服务可用后，复测聊天发送动作端到端 200
  - 普通用户 `user001` 登录后在 `/chat` 发送“请简单介绍灵山胜境”，页面成功展示完整 AI 回复
  - 聊天页面控制台无 error/warn
- [x] `Chat.vue`、`Chat-2.0.vue`、`TouristMap.vue`、`useScenicWarmReminder.js` 统一发送 `query` 字段
- [x] 前端生产构建验证通过
- [x] 补充更完整的表单写入类联调：地图新增/编辑、预约规则/时段新增
  - 2026-07-13：管理端页面新增预约规则 `15:30-16:30` 和临时时段 `17:30-18:30` 成功，控制台无 error/warn
- [x] 预约规则/时段写入 smoke 清理策略已验证
  - 使用唯一 remark 标记定位本次测试记录
  - 清理前确认时段 `reserved_count=0` 且订单引用为 0
  - 按时段后规则顺序精确删除 ID 91 / 8，复查无残留

完成标准：

- 前端主要页面可全部跑通

---

## 阶段 I：下线旧结构并清理

### I1. 清理 Java Back

前提：

- 对应能力已在 `python-back` 稳定运行

动作：

- 停止依赖旧 Java 服务
- 删除或归档 Java 业务模块

已完成：

- [x] `python-back` 新增 Agent 预约内部兼容路由：`/api/v1/reservation/agent/spots/enabled`、`/spots/search`、`/slots/match`、`/slots/recommend`、`/orders`、`/orders/recent`、`/orders/{reservationNo}/cancel`
- [x] `python-back` 新增 Agent 路线内部兼容路由：`POST /api/v1/map/agent/routes/geo/generate`
- [x] `wanlv-agent/config/agent.yml` 和 `agent.wanlv.yml` 的 `backend.base_url` 已从 Java back `8080` 切到 `http://127.0.0.1:8081/api/v1`
- [x] `wanlv-agent` 万旅后端客户端默认兜底地址已从 Java back `8080` 切到 `http://127.0.0.1:8081/api/v1`

验证：

- [x] `python-back` 单进程运行在 `8081`，避免 Windows 下 `uvicorn --reload` 反复刷日志
- [x] HTTP smoke：Agent 预约 enabled/search/recommend 内部路由均返回 200
- [x] HTTP smoke：Agent 定制路线 `/map/agent/routes/geo/generate` 返回 200，`data=true`
- [x] Agent 工具调用链 smoke：`list_enabled_reservation_spots.invoke(...)` 走 `python-back` 返回 200
- [x] Agent 工具调用链 smoke：`generate_agent_route_geo.invoke(...)` 走 `python-back` 返回 200
- [x] 排除归档 Java 工程后，运行时 `8080` 残留只剩已修复的 Agent 客户端兜底地址
- [x] `wanlv-agent/docs/agent-uml-overview.md` 主链路已从 `wanlv-back` 更新为 `python-back`
- [x] `wanlv-agent/docs/agent-chat-storage-design.md` profile sync-back 说明已从 `wanlv-back` 更新为 `python-back`
- [x] 2026-07-12 运行验证：`python-back` 预约 search/recommend、Agent 路线 geo generate、知识文档列表均返回 200

剩余：

- [x] `wanlv-back` 采用原位只读归档：新增 `ARCHIVED.md` 与 README 顶部警示，保留 Git 历史和 parity 对照路径，禁止继续作为运行后端或承接业务开发
- [x] Agent 应用身份从 `wanlv-back` 迁移为 `wanlv-system`
  - Agent store 新增 `legacy_app_codes` 双读，可用新旧 scope 查询同一迁移后会话
  - 新增 `scripts/migrate-agent-app-code.py`，默认 dry-run，`--apply` 在同一 MySQL 事务内迁移业务库与 Agent 库
  - 迁移前完成目标冲突检查；本地迁移提交后再次 dry-run，所有旧值计数均为 0
  - `python-back` 默认配置、`.env.example` 与当前 `.env` 已切到 `WANLV_AGENT_DEFAULT_APP_CODE=wanlv-system`
- [x] 活动配置与文档示例不再把 Java 8080 作为后端目标；Agent README 示例已改为 `8081/api/v1`
- [x] python-back 与 Agent 已验证可任意顺序独立启动；`运行指令.txt` 已移除固定启动顺序要求

`WANLV_AGENT_DEFAULT_APP_CODE=wanlv-back` 命名债审计：

- 当前结论：`wanlv-back` 作为服务模块已原位归档；Agent 活动 `app_code` 已迁移为 `wanlv-system`，`wanlv-back` 仅作为 legacy read alias 保留
- 代码用途：
  - `python-back` 默认将该值填入 Agent chat / session bind 请求
  - `wanlv-agent` 会将 `app_code` 写入 session scope，生成类似 `tenant-wanlv.app-wanlv-back.assistant-...::session_...` 的 `session_code`
  - `agent_session` 查询会按 `session_code + tenant_id + app_code + assistant_code` 过滤，且存在 `(tenant_id, app_code)` 索引
  - `python-back` 的会话分析报告、Agent 预约单和路线 geo 结果会继续保存 `app_code`
- 数据库迁移结果（2026-07-13）：
  - `wanlv_agent.agent_session`：10 条旧 app code 已迁为 `wanlv-system`；9 条带 scope 的 session code 同步迁移
  - `agent_message`、`agent_context_snapshot`、`agent_user_profile_snapshot`、`agent_langchain_message` 中旧 scope 已同步迁移
  - `wanlv.session_analysis_report`：1 条旧 app code 已迁为 `wanlv-system`
  - `wanlv.spot_reservation_order`：当前 `app_code` 为空 21 条
  - `wanlv.agent_route_geo`：当前 `app_code` 为空 5 条
- 改名前置条件：
  - 明确新命名，例如 `wanlv` / `wanlv-system` / `wanlv-agent`
  - 先补双读策略：新请求可读旧 `app_code=wanlv-back` 会话，或 session 查询改为优先按完整 `session_code` 兼容历史 scope
  - 再做数据迁移或保留 legacy namespace 映射，覆盖 `agent_session`、`session_analysis_report`、预约单、路线 geo 等保存 `app_code` 的表
  - 最后再更新 `.env` / `config.py` 默认值与文档中的身份标识说明

完成标准：

- `wanlv-back` 不再是运行主链路的一部分
- Java 工程有明确只读归档标识，8080 无监听
- 活动 Agent app code 为 `wanlv-system`，历史 `wanlv-back` 数据已迁移且保留双读能力

### I2. 清理 Agent 中遗留旅游结构

前提：

- `python-back` 已承接旅游业务

动作：

- 删除遗留旅游工具实现
- 删除遗留旅游识别逻辑
- 删除遗留旅游数据文件
- 删除专属配置硬编码

已完成：

- [x] `agent_service/core/tools/registry.py` 不再显式 import 或分支判断 `wanlv` 工具
- [x] 默认外部工具改为根据 `enabled_external_toolkits` 动态加载 `agent_service.adapters.{toolkit}.tools`
- [x] `wanlv` 适配器通过 `agent_service/adapters/wanlv/tools/__init__.py#get_tools()` 暴露自身工具集合
- [x] `wanlv` 聊天上下文构造已拆到 `agent_service/adapters/wanlv/services/context_builder.py`
- [x] `chat_capability_service.py` 只保留会话解析、后端上下文注入和 Agent 调用编排
- [x] 新增 `agent_service/adapters/registry.py`，统一动态加载 adapter 工具、manifest、capability hook
- [x] `utils/config_handler.py` 的 external manifest 与 request context headers 已改为通过 adapter capability 动态发现
- [x] `service/agent_capability_service.py` 和 `service/agent_session_service.py` 不再硬编码 Wanlv 包路径，改为按当前 adapter 动态分发
- [x] `service/session_analysis_service.py` 的景区名推断改为 adapter 可选 hook：`infer_analysis_subject_name`
- [x] 删除未使用的旧桥接文件 `service/scenic_area_service.py`
- [x] 新增通用 session binding 协议：`SessionBindingDTO` / `SessionBindingVO`
- [x] 新增通用路由：`POST /session/bind`
- [x] 旧路由 `POST /session/scenic-area/bind` 保留兼容，并在内部转换为 `binding_type=scenic_area`
- [x] Wanlv adapter 实现 `bind_session(...)`，将通用 binding 映射到现有景区绑定逻辑
- [x] 新增 `agent_service/core/tools/external_request.py`，抽出 manifest-driven backend invocation 通用 DTO 基类
- [x] 预约/路线 DTO 改为继承 `ExternalToolRequestDTO`，不再各自重复实现校验、query/body 转换和 backend invocation 构造

验证：

- [x] `py_compile` 通过：核心工具 registry、Wanlv 工具入口、Wanlv 后端客户端
- [x] `get_default_tools()` 在 `wanlv` 配置下仍返回核心工具 + 预约工具 + 路线工具
- [x] Wanlv 上下文构造 smoke 通过：景区绑定提示和 `runtime_context_payload` 保持原行为
- [x] `get_agent_service_capabilities()` 仍返回 Wanlv 外部工具 manifest 和 `X-Agent-Scenic-Area-Id`
- [x] `service/`、`utils/`、`agent_service/core/` 不再直接 import Wanlv adapter 包路径
- [x] `get_agent_service_capabilities()` 同时声明 `/session/bind` 与兼容路由 `/session/scenic-area/bind`
- [x] DTO invocation smoke 通过：预约搜索、取消预约、创建预约、定制路线仍能生成正确后端调用
- [x] `wanlv-web/src/views/chat/Chat.vue` 已改为直接调用 `bindSessionApi(...)`，不再引用旧 `bindSessionScenicAreaApi(...)`
- [x] `wanlv-web/src/api/chat.js` 已移除旧 `bindSessionScenicAreaApi(...)` 兼容导出，运行代码中旧方法名已清零
- [x] Agent capabilities 新增 `service.legacy_routes.session_scenic_bind` 开关；当前 Wanlv 配置已切为 `false`，不再声明旧 `/session/scenic-area/bind`
- [x] 重启 Agent 后验证：`/service/capabilities` 仅声明 `session_bind`，不再声明 `session_scenic_bind`
- [x] 旧 endpoint 兼容验证：`POST /session/scenic-area/bind` 仍返回 200，不受 capability 隐藏影响
- [x] `python-back` 与 Agent 旧 scenic bind endpoint 均增加 `Deprecation: true` 和 `X-Wanlv-Replacement-Endpoint` 响应头，并记录 deprecated endpoint warning 日志
- [x] 运行态验证：旧 `python-back /api/v1/agent/session/scenic-area/bind` 和 Agent `/session/scenic-area/bind` 均返回 200，并带 deprecation headers
- [x] 新增本地观察脚本：`powershell -ExecutionPolicy Bypass -File ./scripts/observe-legacy-scenic-bind.ps1`，统计旧 scenic bind 命中次数、最近命中位置和来源端口
- [x] `wanlv-web` build 通过；首次普通沙箱构建因 Windows `esbuild spawn EPERM` 失败，提升权限重跑成功

剩余：

- [x] 删除旧 `/session/scenic-area/bind` 与 scenic DTO/VO；主调用链仅保留 `/session/bind`
  - python-back 与 Agent 旧 endpoint 已删除，OpenAPI 中均不存在且 HTTP 实测均返回 404
  - Agent 通用 `bind_session(...)` 已直接执行 scenic area 数据写入，不再转换成旧 DTO/VO
  - 旧 capability 开关与 deprecation 观察脚本已删除
  - 通用绑定内存仓库 smoke 通过，仍写入 scenic area、source、confirmed 与 contextJson
- [ ] 后续优化：LangChain tool 仍需要显式 Python 函数签名，暂不强行改成完全动态工具生成，避免影响模型 tool schema

旧 scenic binding 兼容债删除清单：

- 删除结果（2026-07-13）：
  - python-back `/api/v1/agent/session/scenic-area/bind` 已删除
  - Agent `/session/scenic-area/bind` 已删除
  - 前端旧 `bindSessionScenicAreaApi(...)` 方法名此前已从运行代码移除
- 删除前置条件：
  - `rg "session/scenic-area/bind|bindSessionScenicAreaApi|SessionScenicAreaBind|bind_session_scenic_area"` 仅剩文档历史记录
  - 前端页面改为直接调用 `bindSessionApi(...)`（已完成）
  - 运行 `scripts/observe-legacy-scenic-bind.ps1` 观察 deprecation warning 日志和旧 endpoint 命中情况，确认观察期内没有新增外部调用
  - `service.legacy_routes.session_scenic_bind` 改为 `false` 后完成 capability smoke，确认 `/service/capabilities` 不再声明 `session_scenic_bind`（已完成）
- 可删除/改名文件与入口：
  - [x] `python-back/app/api/routes/agent.py` 中旧 `/session/scenic-area/bind` endpoint
  - [x] `python-back/app/domain/report/schemas.py` 中 `SessionScenicAreaBindRequest` / `SessionScenicAreaBindVO`
  - [x] `python-back/app/services/agent_gateway_service.py` 中 `bind_session_scenic_area(...)`
  - [x] `wanlv-agent/agent_service/api/session_routes.py` 中旧 `/session/scenic-area/bind` endpoint
  - [x] `wanlv-agent/pojo/dto/session_scenic_area_bind_dto.py`
  - [x] `wanlv-agent/pojo/vo/session_scenic_area_bind_vo.py`
  - [x] `wanlv-agent/service/agent_session_service.py` 中 `bind_session_scenic_area(...)`
  - `wanlv-web/src/api/chat.js` 中 `bindSessionScenicAreaApi(...)`（已删除）
- 不应在本清理中误删：
  - `scenicAreaId`、`scenicAreaConfirmed` 等前端状态字段仍表示旅游业务会话状态，不等同于旧 API 兼容债
  - Wanlv adapter 内部的 `scenic_area` 业务语义仍属于项目 adapter 边界，后续需等旅游上下文进一步迁出后再处理

完成标准：

- `agent-service` 中不再残留核心旅游耦合
- 当前结论：`I2` 完成；旧 scenic binding DTO/API 边界已删除，旅游语义仅保留在 Wanlv adapter 必需实现内，通用 binding 不再依赖旧协议

---

## 10. 文件级优先改造目标

以下文件是后续优先处理点。

### 优先级 P0

- `wanlv-agent/agent_service/core/tools/registry.py`
  - 目标：默认工具注册去旅游内置化

- `wanlv-agent/agent_service/adapters/wanlv/services/chat_capability_service.py`
  - 目标：移除旅游上下文主导权

- `wanlv-agent/agent_service/adapters/wanlv/tools/reservation_tools.py`
  - 目标：迁出预约业务实现

- `wanlv-agent/agent_service/adapters/wanlv/tools/route_tools.py`
  - 目标：迁出路线业务实现

- `wanlv-back/src/main/java/com/example/wanlvback/service/impl/ChatServiceImpl.java`
  - 目标：未来由 `python-back` 重建等价协调层

### 优先级 P1

- `wanlv-agent/config/agent.yml`
- `wanlv-agent/utils/config_handler.py`
- `wanlv-agent/agent_service/adapters/wanlv/clients/*`
- `wanlv-agent/data/*`

目标：

- 删除 `wanlv` 专属默认配置
- 把数据所有权迁出 Agent

---

## 11. 每阶段完成定义

为了避免“写了很多代码但系统边界没真正变化”，每阶段必须满足完成定义。

### 11.1 阶段完成标准

每个阶段完成时都要回答：

1. 这个阶段把职责边界推进了吗
2. 这个阶段是否降低了旧结构依赖
3. 这个阶段是否让下一阶段更容易推进
4. 是否留下了必须回头返工的临时结构

如果第 4 条答案是“是”，则必须在本文档里补记技术债。

### 11.2 不算完成的情况

以下情况不算完成：

- 只是把 Java 代码照搬成 Python，但边界没变
- 只是把接口换了名字，但旅游逻辑仍在 Agent 里
- 前端能跑，但新旧后端并存且职责混乱
- 只是增加了一层代理，却没有改变真实所有权

---

## 12. 推进纪律

后续实际执行时遵守以下纪律：

- 每次只做一个明确阶段或一个明确子任务
- 每次做完都回到本文档核对是否偏航
- 如果发现更优路径，先更新本文档再改代码
- 不在未迁完前大规模美化或重写非核心代码

---

## 13. 下一步执行入口

截至 2026-07-13，工程骨架、认证用户、旅游主数据、预约、报表和前端主链路迁移均已完成主体实施。后续按以下收尾顺序逐项推进，每项都必须经过“实现或确认 -> 验证 -> 更新蓝图和 inventory”后再进入下一项：

1. 关闭 E2：完成管理端预约运营大屏连接 `python-back` 的页面级运行验证（已完成）
2. 关闭 D：完成地图/路线 Java parity 决策、真实数据库验证及地图写入页面联调（已完成）
3. 关闭 H：模型服务可用后完成聊天端到端 200，并补预约规则/时段等写入流程验证与清理策略（已完成）
4. 完成 G4：知识内容正式持久化、页面管理、生产 Chroma 目录策略和 Agent 本地 fallback 清理（已完成）
5. 完成 G3/G5：将 external tool manifest 所有权迁出 Agent，并继续迁移景区识别与旅游上下文主导权（已完成）
6. 完成 I2：观察旧 scenic bind 调用后，删除旧路由、DTO/VO 和兼容导出结构（已完成）
7. 完成 I1：确定 `wanlv-back` 归档方式，并在具备双读和数据迁移方案后处理历史 `app_code` 命名债（已完成）

当前正在执行：

- [x] 第 1 项：E2 管理端预约运营大屏页面级运行验证
- [x] 第 2 项：D 地图/路线 parity、真实数据库与写入流程验证
- [x] 第 3 项：H 聊天端到端与预约写入流程验证
- [x] 第 4 项：G4 知识内容正式持久化与生产部署收口
- [x] 第 5 项：G3/G5 Agent external tool manifest、景区识别与旅游上下文进一步解耦
- [x] 第 6 项：I2 旧 scenic bind 与兼容导出结构清理
- [x] 第 7 项：I1 Java back 原位归档与历史 app code 迁移

---

## 14. 文档维护规则

后续每推进一步，都允许更新本文档，但更新范围仅限：

- 调整步骤顺序
- 补充已发现的耦合点
- 标记已完成项
- 记录技术债

不允许随意改变总目标：

- `python-back` 是唯一业务后端
- `agent-service` 是通用 Agent 服务
- 旅游业务必须回到 `python-back`
