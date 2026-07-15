# Agent / Backend 重构整理（2026-06）

本文档用于整理本轮 `wanlv-agent` 与 `wanlv-back` 的重构内容，方便后续继续推进独立 Agent Service 化、接口联调和问题排查。

## 1. 这轮改动的目标

本轮改动的核心目标不是“单纯修 bug”，而是把当前项目从“业务后端和 agent 强耦合”逐步收口成下面的结构：

- `wanlv-agent`
  - 成为独立的 Agent Service
  - 自己管理会话、记忆、RAG、工具编排
  - 尽量不直接依赖 `wanlv-back` 的业务表
- `wanlv-back`
  - 成为业务能力提供方
  - 通过 HTTP API 向 agent 提供预约、路线、景区、画像等能力
  - 开始识别 agent 传来的上下文 header 与审计字段

简单说，就是把当前系统往“可复用 agent 服务 + 项目业务适配层”的方向推进。

## 2. Agent 侧已经完成的改动

### 2.1 代码分层重构

`wanlv-agent` 已经从原来的混合结构，拆成了更清晰的分层：

- `agent_service/core`
  - 通用工具协议
  - memory / chat history
  - session identity
- `agent_service/repositories`
  - MySQL repository
  - Chroma vector repository
- `agent_service/adapters/wanlv`
  - 万旅项目专用 tools
  - backend clients
  - service adapter

兼容层仍然保留了一部分旧路径：

- `service/*`
- `utils/chat_history.py`
- `utils/agent_chat_store.py`
- `agent/tools/*`

这些旧路径现在主要起“转发壳”的作用，避免一次性打断现有调用。

### 2.2 tool / client 边界重构

以前 agent 的工具层会自己拼后端 URL、路径和请求；现在已经拆成：

- tools：只负责模型可调用协议、参数整理、错误包装
- clients：只负责和 `wanlv-back` 通信

已经拆出来的 client 包括：

- `reservation_client.py`
- `route_client.py`
- `backend_client.py`

这一步的意义是：以后如果接别的项目，优先替换 adapter client，而不是重写 agent 核心。

### 2.3 session_code 收口

原来 `session_code` 只是类似：

```text
session_20260619_5
```

现在 agent 侧已经支持带作用域的规范化会话号，比如：

```text
tenant-wanlv.app-scenic-web.assistant-travel-agent::session_20260619_5
```

相关逻辑已经抽到：

- `agent_service/core/session/session_identity.py`

同时会话上下文开始支持：

- `tenant_id`
- `app_code`
- `assistant_code`
- `channel`
- `end_user_id`

### 2.4 Agent API 收口

`wanlv-agent` 当前主要接口包括：

- `GET /health`
- `GET /service/meta`
- `GET /service/capabilities`
- `POST /chat`
- `POST /session-analysis/trigger`
- `POST /session-analysis/query`
- `POST /session/scenic-area/bind`

其中：

- `/chat` 已支持不传 `session_id` 自动生成
- 响应里已支持回传 `session_id`
- agent 对 backend 调用时已经统一带 `X-Agent-*` headers

### 2.5 当前启动状态

本地验证结果：

- `wanlv-agent` 可以正常导入
- FastAPI startup 可以完成
- `/health` 可正常返回

已确认 `wanlv-agent` 是可启动的。

## 3. Backend 侧已经完成的改动

### 3.1 聊天请求/响应 DTO 通用化

`wanlv-back` 这边的 `/agent/chat` 已经补齐了通用上下文字段。

请求 DTO（前端 -> backend）已支持：

- `tenantId`
- `appCode`
- `assistantCode`
- `channel`
- `endUserId`
- `contextJson`
- `metadataJson`

对应文件：

- `pojo/dto/ChatAskDTO.java`

backend -> agent 的请求 DTO 也已经同步补齐 snake_case 字段：

- `tenant_id`
- `app_code`
- `assistant_code`
- `channel`
- `end_user_id`
- `context_json`
- `metadata_json`

对应文件：

- `pojo/dto/AgentChatRequestDTO.java`
- `utils/AgentChatHttpUtil.java`

### 3.2 聊天响应 sessionId / sessionCode 修复

之前 backend 存在一个问题：

- `sessionCode` 有值
- `sessionId` 被硬编码成 `null`

已经修复为：

- backend 会接住 agent 返回的会话字段
- `sessionId` 不再固定为 `null`
- 当前阶段 `sessionId` 与 `sessionCode` 保持同值，作为同一个可用会话标识

涉及文件：

- `pojo/vo/AgentChatResponseVO.java`
- `pojo/vo/ChatAnswerVO.java`
- `service/impl/ChatServiceImpl.java`

### 3.3 backend -> agent 通用上下文透传

`wanlv-back` 发给 `wanlv-agent` 时，已经开始统一透传：

- `tenant_id`
- `app_code`
- `assistant_code`
- `channel`
- `end_user_id`
- `context_json`
- `metadata_json`

同时 backend 会补默认值：

- `default-tenant-id`
- `default-app-code`
- `default-assistant-code`
- `default-channel`

配置在：

- `src/main/resources/application.yml`

### 3.4 reservation / route internal API 反向收口

backend 现在开始正式消费 agent 发来的 `X-Agent-*` headers：

- `X-Agent-Session-Code`
- `X-Agent-Tenant-Id`
- `X-Agent-App-Code`
- `X-Agent-Assistant-Code`
- `X-Agent-Channel`
- `X-Agent-End-User-Id`
- `X-Agent-User-Id`
- `X-Agent-Scenic-Area-Id`
- `X-Agent-Tool-Operation`

统一解析器：

- `utils/AgentRequestContextResolver.java`
- `pojo/dto/AgentRequestContextDTO.java`

目前已经接入到的后端能力包括：

- 预约相关 service
  - spots 查询
  - recent orders
  - create order
- 路线相关 service
  - generate agent route geo

### 3.5 controller 层入口日志补齐

现在 controller 层也开始打印 agent request context 摘要，做到入口日志与 service 日志一致。

涉及接口主要包括：

- `/reservation/agent/spots/enabled`
- `/reservation/agent/spots/search`
- `/reservation/agent/slots/match`
- `/reservation/agent/orders/recent`
- `/reservation/agent/slots/recommend`
- `/reservation/agent/orders`
- `/reservation/agent/orders/{reservationNo}/cancel`
- `/map/agent/routes/geo/generate`
- `/map/agent-route-geos/latest`

涉及文件：

- `controller/SpotReservationController.java`
- `controller/MapController.java`

## 4. 数据库与审计字段收口

### 4.1 新增的订单审计字段

`spot_reservation_order` 已经开始支持以下 agent 审计字段：

- `tenant_id`
- `app_code`
- `assistant_code`
- `channel`
- `end_user_id`
- `request_context_json`

同时已有字段继续保留：

- `agent_session_code`
- `client_request_id`
- `remark`

### 4.2 新增的路线审计字段

`agent_route_geo` 已经开始支持以下 agent 审计字段：

- `agent_session_code`
- `tenant_id`
- `app_code`
- `assistant_code`
- `channel`
- `end_user_id`
- `request_context_json`

### 4.3 审计字段的写入逻辑

目前已完成：

- Agent 预约下单时，订单会写入当前 request context 快照
- Agent 路线生成时，路线记录也会写入当前 request context 快照

涉及核心文件：

- `service/impl/SpotReservationServiceImpl.java`
- `service/impl/MapServiceImpl.java`
- `pojo/entity/SpotReservationOrder.java`
- `pojo/entity/AgentRouteGeo.java`
- `resources/mapper/SpotReservationOrderMapper.xml`
- `resources/mapper/AgentRouteGeoMapper.xml`

### 4.4 schema 初始化兼容处理

一开始我们尝试在 `wanlv.sql` 里直接加：

```sql
ALTER TABLE ... ADD COLUMN IF NOT EXISTS ...
```

但你本地 MySQL 对这个语法不兼容，导致 backend 启动失败。

后来已经改成：

- `wanlv.sql` 里只负责描述基础建表
- `BackendSchemaBootstrap` 启动时自己检查缺失字段
- 如果列不存在，再逐列补齐

涉及文件：

- `bootstrap/BackendSchemaBootstrap.java`

这一步已经修复了启动阶段的 SQL 兼容问题。

## 5. 后台查询可见性补齐

为了避免每次都直接查库，这轮还把新审计字段补进了后台已有 VO。

### 5.1 订单 VO 已补字段

`SpotReservationOrderVO` 当前已支持返回：

- `agentSessionCode`
- `tenantId`
- `appCode`
- `assistantCode`
- `channel`
- `endUserId`
- `requestContextJson`

涉及文件：

- `pojo/vo/SpotReservationOrderVO.java`
- `service/impl/SpotReservationServiceImpl.java`

### 5.2 路线 VO 已补字段

`AgentRouteGeoVO` 当前已支持返回：

- `agentSessionCode`
- `tenantId`
- `appCode`
- `assistantCode`
- `channel`
- `endUserId`
- `requestContextJson`

涉及文件：

- `pojo/vo/AgentRouteGeoVO.java`
- `service/impl/MapServiceImpl.java`

### 5.3 现在可以直接看的接口

订单侧：

- `/reservation/admin/orders`
- `/reservation/orders/my`
- `/reservation/agent/orders/recent`

路线侧：

- `/map/agent-route-geos/latest`

这些接口现在已经能直接把 agent 审计字段返回出来。

## 6. 联调过程中确认过的事实

### 6.1 agent 可以启动

本地验证过：

- `wanlv-agent` 可导入
- `/health` 正常
- FastAPI startup 正常

### 6.2 back 可以启动

本地实际遇到过两类启动问题：

1. SQL schema 兼容问题
   - 已通过 `BackendSchemaBootstrap` 修复
2. `8080` 端口占用
   - 这不是代码错误，而是已有旧进程占住端口

### 6.3 端口联调现状

联调时需要特别注意：

- `wanlv-back` 默认使用 `8080`
- `wanlv-agent` 需要和 backend 配置里的 `wanlv.agent.base-url` 端口保持一致

如果 backend 配的是：

```yaml
wanlv:
  agent:
    base-url: http://127.0.0.1:8000
```

那 agent 就应该跑在 `8000`。

## 7. 当前还没有做的内容

本轮暂时没有继续展开这些点：

- 没有新增专门的“审计排障聚合接口”
- 没有把所有历史旧 service / utils 路径彻底删除
- 没有把 agent 完全拆成独立仓库
- 没有做多项目多租户下的完整数据库主键设计重构
- 没有正式引入第二个项目 adapter 做复用验证

这些都可以作为下一阶段工作。

## 8. 下一步建议

如果继续推进，我建议按下面顺序来：

1. 先把 `wanlv-agent` 稳定统一启动到 backend 配置指定端口
2. 跑通 `wanlv-back -> wanlv-agent -> backend internal API` 的完整联调
3. 补一个内部审计排障接口
   - 最近一条 agent 订单审计视图
   - 最近一条 agent 路线审计视图
4. 再考虑把旧兼容层继续收口
5. 最后再推进真正的多项目接入设计

## 9. 本轮最重要的结果

如果只记三句话，可以记这三条：

1. `wanlv-agent` 已经不再是简单的项目内工具脚本，而是在往独立 Agent Service 演进。
2. `wanlv-back` 已经开始正式识别 agent 上下文，并把这些上下文写进订单和路线审计链路。
3. 现在很多联调与排障信息已经可以直接从后台接口结果里看到，不再必须手动查库。
