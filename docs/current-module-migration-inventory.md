# Current Module Migration Inventory

## 1. 文档目的

这份文档对应蓝图中的第一步：盘点当前仓库代码归属。

它解决的问题不是“未来应该怎样”，而是“当前仓库里的每块代码，后面到底怎么处理”。

本文档由 A2 阶段创建，但不是一次性盘点。D-I 阶段每次发生模块迁移、职责归属变化、兼容层瘦身或文件删除，都需要同步更新本清单。

使用规则：

- 后续每开始一个迁移任务，先看这份文档
- 如果某个模块的归属变化，先更新这份文档，再改代码
- 如果某个目录暂时保留为兼容层，也要明确标记为“临时保留”
- 每完成一个 G/H/I 类边界调整阶段，必须回查本清单是否需要新增、改状态或标记已迁移

维护状态：

- [x] A2 初始盘点完成
- [x] G1-G4 已回补同步到本清单
- [ ] 后续阶段仍需持续维护，直到旧结构下线和兼容层清理完成

---

## 2. 状态说明

本清单使用以下状态：

- `保留在 agent-service`
  - 最终仍属于通用 Agent 服务
- `迁移到 python-back`
  - 当前不该继续留在 Agent 或 Java back，后续迁到 Python 业务后端
- `前端保留`
  - 最终仍留在 `wanlv-web`
- `临时兼容保留`
  - 当前还需要存在，但未来会被替换或瘦身
- `迁移后删除`
  - 完成迁移后不应继续存在
- `待复核`
  - 当前先保守标记，后续结合实现细节再确认

优先级说明：

- `P0`
  - 会直接影响边界拆分，必须优先处理
- `P1`
  - 紧跟主链路的重要模块
- `P2`
  - 可在主体迁移后清理

---

## 3. 仓库级结论

### 3.0 最近同步状态

截至 2026-07-13，本清单已同步以下边界变化：

- G1：Tool Registry 已从默认旅游工具改为 core builtin + external injected tools
- G2：聊天核心链路已改为 runtime context 注入，旅游上下文由 adapter 提供
- G3：预约/路线工具已改为薄代理；工具声明和校验的权威来源已迁入 `python-back` manifest 接口
- G4：知识内容来源已从 Agent 本地目录切到 `python-back` backend provider，本地目录仅作 fallback
- G4 完成（2026-07-13）：新增 `knowledge_content_document` 正式内容表和 Repository，3 份文档已幂等导入；Agent fallback 已关闭，本地副本已归档，数据库知识训练复测通过
- E2：预约订单与运营大屏后端能力已迁移完成；2026-07-13 管理端页面级运行验证通过
- D：地图/路线迁移、Java parity 修正、真实数据库生成及管理端景区新增/编辑/删除闭环已于 2026-07-13 验证完成
- F2：session analysis 的业务索引、查询、统计与管理端接入已完成；复杂图表和导出作为后续增强
- H：前端主请求目标已切换到 `python-back`；聊天端到端和部分写入流程仍待补验
- H 聊天补验（2026-07-13）：修复四处前端 `content/query` 协议不一致，HTTP 与普通用户 `/chat` 页面发送均端到端返回 AI 回复；生产构建通过
- H 写入补验（2026-07-13）：管理端预约规则、临时时段新增成功；清理前确认无预约和订单引用，精确删除本次测试记录后数据库无残留
- I：I1/I2 已完成；Java 工程原位只读归档，Agent 身份迁为 `wanlv-system`，旧 scenic bind 已删除
- 启动韧性（2026-07-14）：Agent manifest 增加 last-known-good 缓存；无后端/无缓存可降级启动，后端恢复后工具列表可由 0 动态恢复为 8，python-back 与 Agent 不再有固定启动顺序

后续每完成一个阶段，应在本节补充同步状态，并回查对应模块条目。

当前执行顺序以蓝图第 13 节为准；第 1—7 项收尾任务均已完成，后续仅处理蓝图中明确列出的增强项。

### 3.1 `wanlv-back`

结论：

- 是已退出运行链路的旧业务后端
- 职责已由 `python-back` 接管
- 原位保留仅用于历史实现和 parity 对照

状态：

- `已原位只读归档`

最终处理：

- 业务能力逐步迁入 `python-back`
- 已新增 `ARCHIVED.md` 与 README 归档警示；禁止启动、部署或继续新增业务能力

### 3.2 `wanlv-agent`

结论：

- 当前是 Agent 服务主体
- 其中一部分属于未来 `agent-service`
- 另一部分是旅游项目耦合代码，需要迁出

状态：

- `部分保留在 agent-service`
- `部分迁移到 python-back`
- `部分迁移后删除`

### 3.3 `wanlv-web`

结论：

- 前端项目整体保留
- 主要只需要跟随后端接口迁移与兼容切换

状态：

- `前端保留`

### 3.4 `Wanlv-livetalking`

结论：

- 当前与本次“Java back -> Python back + Agent 去旅游化”主线关系较弱
- 暂不纳入第一批迁移范围

状态：

- `待复核`

处理原则：

- 先不动
- 等主后端重构完成后，再判断是否并入 `python-back` 集成层或继续独立

---

## 4. `wanlv-agent` 模块搬迁清单

## 4.1 直接保留为 `agent-service` 核心

### `wanlv-agent/agent/react_agent.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：Agent 执行编排核心
- 后续动作：
  - 保留
  - 但要改造其工具加载方式，不能默认绑定旅游工具

### `wanlv-agent/agent_service/core/memory/*`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：会话记忆和总结属于 Agent 核心能力
- 注意：
  - 其中如果夹带旅游字段解释，只允许保留中性字段，不允许保留旅游业务规则

### `wanlv-agent/agent_service/core/session/*`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：会话标识、session scope 属于通用能力

### `wanlv-agent/agent_service/core/chat/profile_context.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：用户画像上下文注入是通用能力
- 注意：
  - 仅保留通用画像拼装
  - 不能继续增长旅游专属上下文逻辑

### `wanlv-agent/agent_service/core/chat/chat_context.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：通用用户/session/profile 上下文和基础 runtime context 构建属于 Agent chat 编排能力
- 当前进展：
  - 已承载 `build_base_runtime_context(...)`
  - 已承载基础用户上下文、用户画像上下文和完整 base chat context helper
  - generic chat flow 与 wanlv adapter 已复用该 core helper

### `wanlv-agent/agent_service/core/tools/builtin_tools.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：内建工具是通用 Agent 能力
- 当前进展：
  - `rag_summarize` 已改为懒加载 RAG service，避免导入 registry 时初始化模型/Chroma

### `wanlv-agent/agent_service/core/tools/middleware.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：middleware 属于通用 Agent 运行时能力

### `wanlv-agent/agent_service/core/tools/external_invoker.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：通用 external tool invocation 协议属于 Agent tool calling 框架
- 当前进展：
  - 已作为预约/路线薄代理的统一调用入口

### `wanlv-agent/agent_service/core/tools/external_tool_manifest.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：通用 tool manifest 与 payload 校验能力属于 Agent tool calling 框架
- 当前进展：
  - 已承载 `ExternalToolSpec` / `BackendInvocationSpec` / `validate_tool_payload(...)`

### `wanlv-agent/rag/*`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：RAG 框架、检索和向量能力属于通用智能基础设施
- 注意：
  - 保留检索框架
  - 不保留旅游业务内容所有权
- 当前进展：
  - `rag/vector_store.py` 已改为通过 knowledge source provider 读取文档
  - `rag/knowledge_sources.py` 新增 `backend` 与 `local_directory` provider
  - 默认知识来源已切到 `python-back`，本地目录仅作为 fallback
  - `VectorStoreService` 已增加进程内单例入口，`rag_summarize` 与 `/knowledge/train` 复用同一个 Chroma 连接
  - 已验证 `python-back -> Agent /knowledge/train -> Chroma` 训练链路返回 200

### `wanlv-agent/model/factory.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：模型工厂属于通用 Agent 能力

### `wanlv-agent/utils/http_request_tool.py`

- 状态：`保留在 agent-service`
- 优先级：`P2`
- 原因：通用 HTTP 调用工具，可供 backend gateway 复用

### `wanlv-agent/utils/runtime_context.py`

- 状态：`保留在 agent-service`
- 优先级：`P2`
- 原因：运行时上下文能力可通用复用
- 当前进展：
  - 内部 ContextVar 名称已从 `wanlv_agent_runtime_context` 改为中性 `agent_runtime_context`

### `wanlv-agent/utils/prompt_loader.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：prompt 装载机制属于 Agent 核心
- 注意：
  - 机制保留
  - 旅游模块化 prompt 内容后续要拆出去

### `wanlv-agent/agent_service/repositories/mysql/agent_chat_store.py`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：Agent 自己的会话、快照、记忆存储应由 Agent 维护
- 注意：
  - 只保留 Agent 自有数据
  - 不演化为旅游业务主数据库

### `wanlv-agent/db/agent_chat_schema.sql`

- 状态：`保留在 agent-service`
- 优先级：`P2`
- 原因：Agent 自身 chat schema 仍需要
- 注意：
  - 后续应检查字段命名是否仍过度带旅游语义

---

## 4.2 需要改造后保留在 `agent-service`

### `wanlv-agent/agent_service/core/tools/registry.py`

- 状态：`临时兼容保留`
- 优先级：`P0`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 已解除：核心层不再直接依赖 `wanlv` 适配器
  - 已解除：默认工具注册不再内置旅游工具
- 后续动作：
  - 后续如需新增项目工具，继续通过 adapter registry / manifest 注入
- 当前进展：
  - 已拆分 `get_core_builtin_tools()`、`get_external_tools()`
  - `wanlv` 工具已改为通过 `enabled_external_toolkits` + `agent_service.adapters.registry` 动态注入
  - 不配置 `wanlv` 时默认只加载 core builtin tools

### `wanlv-agent/api_server.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 入口仍 include 了项目/兼容路由
- 后续动作：
  - 保留通用 Agent API
  - 后续将项目/兼容路由迁到 adapter router 或 python-back
- 当前进展：
  - 已拆为轻量入口，仅负责创建 FastAPI app、注册中间件和 include routers
  - 已按 `supported_features` 挂载 routers，通用配置不再挂载旧上传、会话分析和景区绑定路由
  - `/service/capabilities` 已暴露 tools/context/knowledge 能力边界
  - `/knowledge/train` 已作为被 `python-back` 触发的临时兼容入口继续保留
  - `/knowledge/upload` 仍是临时兼容入口，后续主内容入口应切到 `python-back`
  - 已为 `knowledge-upload`、`knowledge-train`、`session-analysis`、`session-bind` 增加 feature gate，未启用时返回 404

### `wanlv-agent/agent_service/api/*`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 最终归属：`保留在 agent-service`
- 原因：HTTP router 组织属于 Agent 服务边界
- 当前进展：
  - `core_routes.py` 承载 health、service meta/capabilities、chat、profile、clear-history
  - `knowledge_routes.py` 承载知识上传/训练兼容路由，向量库依赖已延迟到训练 endpoint 内加载
  - `knowledge_upload_routes.py` 承载旧 `/knowledge/upload` 兼容入口，并与 `/knowledge/train` 分离
  - `session_routes.py` 承载会话分析、通用 `/session/bind` 与旧景区绑定兼容路由，万旅 session adapter 已延迟到 endpoint 内加载
  - `runtime.py` 集中 Agent 单例、chat store、feature gate 与分析失败兜底
  - 显式通用配置下仅导入 `api_server.app` 不会加载万旅 adapter，也不会初始化模型
  - 显式通用配置下 FastAPI 路由表不再包含旧上传、会话分析和景区绑定路由
- 后续动作：
  - 旧 `/session/scenic-area/bind` 保留为兼容入口；主调用链已迁到 `/session/bind`
  - 后续将旧 `knowledge_upload_routes.py` 中项目/兼容路由迁到 adapter router 或 python-back

### `wanlv-agent/app.py`

- 状态：`临时兼容保留`
- 优先级：`P2`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 初始化流程仍与当前项目目录、当前数据形态绑定
- 后续动作：
  - 留到后期统一整理启动过程

### `wanlv-agent/utils/config_handler.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 含 `wanlv` 专属默认值和旅游路径前缀
- 后续动作：
  - 抽掉项目专属默认配置
  - 保留通用配置装载能力
- 当前进展：
  - 已暴露 external tool protocol、adapter manifest、runtime context provider
  - 已暴露 knowledge source provider 与 fallback provider
  - 路径工具已支持绝对路径、`~` 与环境变量展开，便于 runtime 产物迁出源码目录
  - Agent metadata fallback 已中性化：无配置时不再默认 `wanlv` adapter 或 `wanlv-travel-assistant`
  - supported features fallback 已中性化：无配置时仅声明通用 `chat` 与 `knowledge-train`
  - 预约/路线 backend path 不再有代码级默认值，必须来自项目配置
  - 已支持 `AGENT_CONFIG_PATH` 选择 Agent 配置文件，并兼容旧 `WANLV_AGENT_CONFIG_PATH`
  - `/service/capabilities` 的 `api_routes` 已改为按 `supported_features` 动态声明
  - `/service/capabilities` 的 `request_context_headers` 已改为按 adapter 动态声明，通用配置不再暴露景区 header

### `wanlv-agent/service/agent_capability_service.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 仍需兼容当前万旅 chat adapter
- 当前进展：
  - 已从直接导出万旅 chat 服务改为按 `adapter_code` 懒加载项目 adapter
  - 通用配置下走 generic chat flow，不主动导入 `agent_service.adapters.wanlv`
  - generic chat flow 已复用 `agent_service/core/chat/chat_context.py`
- 后续动作：
  - 将万旅旅游上下文拼接继续向 adapter 或 python-back 收敛

### `wanlv-agent/service/agent_session_service.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 会话分析与景区绑定仍是万旅兼容能力
- 当前进展：
  - 已从直接导出万旅 session 服务改为按 feature gate 懒加载
  - 通用配置启动时不主动导入 `agent_service.adapters.wanlv`
- 后续动作：
  - 后续将景区绑定兼容路由拆出 Agent 通用 API

### `wanlv-agent/config/agent.generic.yml`

- 状态：`保留在 agent-service`
- 优先级：`P1`
- 原因：通用 Agent 配置模板，不应默认启用任何项目 adapter
- 当前进展：
  - 默认 `service.name=agent-service`
  - 默认 `enabled_external_toolkits=[]`
  - 默认只声明通用 `chat` 与 `knowledge-train`

### `wanlv-agent/config/agent.wanlv.yml`

- 状态：`万旅部署配置模板`
- 优先级：`P1`
- 原因：万旅项目接入 Agent 时的显式配置，不再作为 Agent 通用默认能力
- 当前进展：
  - 显式声明 `adapter_code=wanlv`
  - 显式启用 `enabled_external_toolkits=["wanlv"]`
  - 显式配置预约/路线 backend path

### `wanlv-agent/config/chroma.yml`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 最终归属：`保留在 agent-service`
- 当前问题：
  - 仍包含本地 fallback 目录 `data`
  - 当前开发环境使用 `%TEMP%/WanLvSystem` 存放 Chroma runtime 产物，生产部署需换成服务账号可写的稳定目录
- 当前进展：
  - 已新增 `knowledge_source` 配置
  - 默认 `provider=backend`，通过 `python-back` 获取知识文档
  - `fallback_provider=local_directory` 仅用于过渡兜底
  - `persist_directory` 已切到 `%TEMP%/WanLvSystem/chroma_db_backend_hf`
  - `md5_hex_store` 已切到 `%TEMP%/WanLvSystem/md5_backend.text`
- 后续动作：
  - 为生产/部署环境明确 Chroma runtime 目录配置策略
  - 后续稳定后移除或归档本地 fallback 依赖

### `wanlv-agent/prompts/base.md`

- 状态：`待复核`
- 优先级：`P2`
- 说明：
  - 如果是通用系统提示，可保留
  - 如果已经包含旅游规则，需要拆分

---

## 4.3 从 `wanlv-agent` 迁移到 `python-back`

### `wanlv-agent/agent_service/adapters/wanlv/services/scenic_area_service.py`

- 状态：`未使用兼容占位，待 I2 删除`
- 优先级：`P0`
- 原因：景区识别属于旅游业务理解，当前已限制在 Wanlv adapter 边界内，不再进入通用 Agent 核心
- 当前进展：
  - 通用 service/utils/core 不再直接 import 该模块
  - `service/session_analysis_service.py` 通过 adapter capability hook 获取主题推断能力
  - 聊天链路已不再调用本模块；景区解析由 `python-back/AgentContextService` 完成

### `wanlv-agent/service/scenic_area_service.py`

- 状态：`已删除`
- 优先级：`P1`
- 原因：只是对上面旅游识别服务的兼容导出层
- 当前进展：
  - 文件已删除，调用方已改为 adapter capability 或 Wanlv adapter 内部直接调用

### `wanlv-agent/agent_service/adapters/wanlv/tools/reservation_tools.py`

- 状态：`临时兼容保留`
- 优先级：`P0`
- 原因：预约工具的业务实现属于旅游交易域
- 当前进展：
  - 已改为薄代理：函数只组装 DTO 并调用 `ExternalToolInvoker`
  - 工具描述已改为从 adapter manifest 读取
  - 业务实现、校验规则和数据解释继续向 `python-back` 收敛
- 后续动作：
  - 后续由通用 manifest 动态生成 tool 后，可删除显式 Python tool 函数

### `wanlv-agent/agent_service/adapters/wanlv/tools/route_tools.py`

- 状态：`临时兼容保留`
- 优先级：`P0`
- 原因：路线生成工具实现属于旅游业务规则
- 当前进展：
  - 已改为薄代理：函数只组装 DTO 并调用 `ExternalToolInvoker`
  - 工具描述已改为从 adapter manifest 读取
- 后续动作：
  - 后续由通用 manifest 动态生成 tool 后，可删除显式 Python tool 函数

### `wanlv-agent/agent_service/adapters/wanlv/manifests/tool_manifest.py`

- 状态：`临时兼容保留`
- 优先级：`P0`
- 原因：仅为现有 DTO/tool import 保留兼容名称
- 当前进展：
  - 工具描述、参数 schema、后端 path/method 和错误文案已迁到 `python-back`
  - 本文件通过通用远端 provider 按名称取得 spec，不再维护旅游工具清单
- 后续动作：
  - 动态生成 tool 完成后删除本兼容名称模块

### `wanlv-agent/agent_service/adapters/wanlv/clients/reservation_client.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 原因：是 Agent 内部直连旅游后端的专用客户端
- 当前进展：
  - 已通过 `request_invocation(...)` 走通用 backend invocation
- 后续动作：
  - 后续被通用 backend gateway 替代后删除

### `wanlv-agent/agent_service/adapters/wanlv/clients/route_client.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 原因：同上
- 当前进展：
  - 已通过 `request_invocation(...)` 走通用 backend invocation
- 后续动作：
  - 后续被通用 backend gateway 替代后删除

### `wanlv-agent/agent_service/adapters/wanlv/clients/backend_client.py`

- 状态：`待复核`
- 优先级：`P1`
- 原因：
  - 如果改造成通用 backend gateway，可保留
  - 如果仍强绑定 `wanlv` 和旅游路径，应删除后重写
- 当前建议：
  - 先视为“重构保留外壳，重写内部实现”
- 当前进展：
  - 已新增 `request_invocation(...)`，支持 `BackendInvocation` 通用调用协议

### `wanlv-agent/agent_service/adapters/wanlv/clients/request_context.py`

- 状态：`待复核`
- 优先级：`P1`
- 原因：
  - 请求上下文机制可保留
  - 但字段若主要围绕旅游业务设计，需要瘦身

### `wanlv-agent/prompts/modules/reservation.md`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：描述的是旅游业务工具规则，不属于通用 Agent 核心

### `wanlv-agent/prompts/modules/route_recommend.md`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：路线推荐规则属于旅游业务知识

### `wanlv-agent/data/*`

- 状态：`已归档`
- 优先级：`P0`
- 原因：景区知识库原始内容属于业务内容资产
- 当前进展：
  - 现有 3 个 txt 知识文件已复制到 `python-back/knowledge-data/`
  - Agent 默认知识来源已切到 `python-back` backend provider
  - Agent `fallback_provider` 已关闭并完成运行验证
  - 原目录已移动到 `wanlv-agent/archive/knowledge-data-legacy-20260713/`
  - 归档后数据库知识源训练仍返回 200

### `wanlv-agent/pojo/dto/spot_reservation_dto.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 原因：DTO 结构直接服务旅游预约接口，应归业务后端
- 当前进展：
  - backend invocation 元信息与校验规则已迁入 adapter manifest
  - 已继承通用 `ExternalToolRequestDTO`，不再重复实现 manifest 校验、query/body 转换和 backend invocation 构造
  - DTO 仍保留工具参数归一化和 visitor 结构整理；幂等 ID 默认值已迁到 `python-back`
- 后续动作：
  - 后续改为通用 manifest-driven tool 后继续瘦身或删除

### `wanlv-agent/pojo/vo/spot_reservation_vo.py`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：VO 结构服务旅游预约工具结果，应归业务后端

### `wanlv-agent/pojo/dto/agent_route_dto.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 原因：路线工具调用 DTO 属于旅游业务能力接口
- 当前进展：
  - backend invocation 元信息与校验规则已迁入 adapter manifest
  - 已继承通用 `ExternalToolRequestDTO`，不再重复实现 manifest 校验、query/body 转换和 backend invocation 构造
  - DTO 仍保留工具参数归一化
- 后续动作：
  - 后续改为通用 manifest-driven tool 后继续瘦身或删除

### `wanlv-agent/pojo/vo/agent_route_vo.py`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：路线业务返回结果结构属于旅游业务层

---

## 4.4 暂时保留在 `wanlv-agent`，后续瘦身或拆分

### `wanlv-agent/agent_service/adapters/wanlv/services/chat_capability_service.py`

- 状态：`临时兼容保留`
- 优先级：`P0`
- 当前问题：
  - 聊天主链路里直接做景区识别
  - 直接拼旅游上下文
- 最终方向：
  - Agent 聊天主链路保留
  - 旅游语义判断迁出
- 处理意见：
  - 不是整文件删除
  - 是拆成“通用聊天协调层”和“项目旅游上下文层”
- 当前进展：
  - 已复用 core 基础 chat context helper
  - 万旅景区上下文构造已拆到 `context_builder.py`
  - 当前文件只保留会话解析、后端上下文注入和 Agent 调用编排
  - 景区识别、旅游提示、session type 和 retrieval prefix 已由 `python-back` 网关下发
  - Agent 只消费显式 tourism context，不再主导旅游语义判断
- 后续动作：
  - 后续随 I2/G3 wrapper 清理进一步合并通用聊天协调层

### `wanlv-agent/service/agent_capability_service.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 原因：当前是外部服务入口封装层
- 当前进展：
  - 已通过 adapter registry 按 `adapter_code` 动态分发到项目 chat adapter
  - 不再硬编码 `agent_service.adapters.wanlv` 包路径
- 后续动作：
  - 在底层去旅游化后，跟随瘦身

### `wanlv-agent/agent_service/adapters/wanlv/services/session_service.py`

- 状态：`临时兼容保留`
- 优先级：`P1`
- 当前问题：
  - 含 session scenic bind 等旅游语义
- 后续动作：
  - 保留 session analysis 的通用部分
  - 将景区绑定业务迁出

### `wanlv-agent/service/agent_session_service.py`

- 状态：`临时兼容保留`
- 优先级：`P2`
- 原因：当前是上层导出层，等底层调整后一起收口

### `wanlv-agent/service/session_analysis_service.py`

- 状态：`待复核`
- 优先级：`P1`
- 原因：
  - session analysis 作为智能分析能力，原则上应保留在 Agent
  - 但当前实现仍引用景区推断和旅游语义
- 后续动作：
  - 保留分析引擎
  - 删除旅游定制规则

### `wanlv-agent/pojo/dto/session_scenic_area_bind_dto.py`

- 状态：`已删除`
- 优先级：`P1`
- 原因：这是旧 `/session/scenic-area/bind` 兼容协议；主调用链已迁到通用 `SessionBindingDTO`
- 当前进展：
  - I2 已删除旧 endpoint 与 DTO；通用 `SessionBindingDTO` 为唯一会话绑定请求协议

### `wanlv-agent/pojo/vo/session_scenic_area_bind_vo.py`

- 状态：`已删除`
- 优先级：`P1`
- 原因：旧 scenic binding 兼容响应结构；主调用链已迁到通用 `SessionBindingVO`
- 当前进展：
  - I2 已删除旧 VO；通用 `SessionBindingVO` 为唯一会话绑定响应协议

### `wanlv-agent/pojo/entity/scenic_area_detection.py`

- 状态：`适配器兼容保留`
- 优先级：`P1`
- 原因：是旅游领域识别结果实体，当前仍服务 Wanlv chat 兼容响应
- 当前进展：
  - 通用 service/utils/core 已避免直接依赖 Wanlv adapter 包路径
  - 后续可随 chat 响应通用化继续收缩

---

## 4.5 `wanlv-agent` 中可删除的兼容导出目录

### `wanlv-agent/agent/tools/*`

- 包含：
  - `agent_tools.py`
  - `agentRoute_tools.py`
  - `spotReservation_tools.py`
  - `middleware.py`
- 状态：`迁移后删除`
- 优先级：`P2`
- 原因：
  - 这些更像旧结构兼容导出层
  - 真正核心已在 `agent_service/core/tools` 和 `adapters/wanlv/tools`

### `wanlv-agent/utils/chat_history.py`

- 状态：`迁移后删除`
- 优先级：`P2`
- 原因：兼容导出层

### `wanlv-agent/utils/agent_chat_store.py`

- 状态：`迁移后删除`
- 优先级：`P2`
- 原因：兼容导出层

---

## 5. `wanlv-back` 模块搬迁清单

## 5.1 整体判断

`wanlv-back` 的代码绝大多数最终都会迁移到 `python-back`。

因此对这个项目的判断不是“哪些保留”，而是“先迁哪些、哪些只是过渡期间保留”。

阶段 I 当前进展：

- `wanlv-web` 默认请求目标已切到 `python-back`
- `wanlv-agent` 万旅工具后端目标已切到 `http://127.0.0.1:8081/api/v1`
- `wanlv-agent` 万旅后端客户端默认兜底地址已切到 `http://127.0.0.1:8081/api/v1`
- `python-back` 已承接 Agent 预约内部兼容路由 `/reservation/agent/*`
- `python-back` 已承接 Agent 定制路线内部兼容路由 `/map/agent/routes/geo/generate`
- 已验证 Agent 工具调用链可通过 `python-back` 完成预约景点查询与定制路线生成
- 活动 Agent 身份已从 `wanlv-back` 迁为 `wanlv-system`；旧值仅保留为 `legacy_app_codes` 双读别名
- `agent-service` 核心工具 registry 已去掉 `wanlv` 显式导入，改为按 `enabled_external_toolkits` 动态加载适配器工具
- `wanlv` 聊天上下文构造已拆到适配器内的 `context_builder.py`，聊天执行流程不再直接承载旅游上下文细节
- 新增 adapter registry，`config_handler`、聊天门面、session 门面均改为通过当前 adapter 动态发现实现，`service/` 层不再直接 import Wanlv adapter 包路径
- 删除未使用的旧桥接文件 `wanlv-agent/service/scenic_area_service.py`
- Agent 已新增通用 session binding 协议与 `/session/bind` 路由；旧 `/session/scenic-area/bind` 保留兼容并映射为 `binding_type=scenic_area`
- `python-back` 已新增 `/api/v1/agent/session/bind`，旧 `/agent/session/scenic-area/bind` 兼容入口已内部转换到通用 binding
- `wanlv-web/src/api/chat.js` 已新增 `bindSessionApi(...)`，并已移除旧 `bindSessionScenicAreaApi(...)` 兼容导出
- `wanlv-web/src/views/chat/Chat.vue` 已改为直接调用 `bindSessionApi(...)`，运行代码中旧 `bindSessionScenicAreaApi(...)` 方法名已清零
- Agent capabilities 已新增 `service.legacy_routes.session_scenic_bind` 开关；当前 Wanlv 配置已切为 `false`，不再声明旧 `session_scenic_bind`
- 重启 Agent 后验证：`/service/capabilities` 仅声明 `session_bind`，旧 `/session/scenic-area/bind` endpoint 本身仍可调用并返回 200
- `python-back` 与 Agent 旧 scenic bind endpoint 已增加 `Deprecation: true`、`X-Wanlv-Replacement-Endpoint` 响应头和 deprecated endpoint warning 日志，用于观察是否仍有外部调用
- 新增本地观察脚本 `scripts/observe-legacy-scenic-bind.ps1`，可统计旧 scenic bind 命中次数、最近命中位置和来源端口
- Agent 已新增通用 `ExternalToolRequestDTO`，预约/路线 DTO 共用 manifest-driven backend invocation 基类
- 2026-07-12 运行验证：`python-back:8081`、`wanlv-agent:8000`、`wanlv-web:5173` 均可访问；`/agent/session/bind`、旧 scenic 兼容入口、预约 search/recommend、路线 geo generate、知识文档列表均通过 smoke
- I2 已完成：前端仅调用 `bindSessionApi(...)`；python-back 与 Agent 旧 scenic endpoint、DTO/VO、兼容服务方法、capability 开关及观察脚本均已删除
- OpenAPI 验证新 `/session/bind` 保留、旧路由不存在；旧路由 HTTP 实测均返回 404
- `wanlv-back` 已原位只读归档，保留 Git 历史与 parity 对照路径

阶段 I 命名债说明：

- Java 模块含义已归档；活动 Agent `app_code` 已统一为 `wanlv-system`
- Agent store 支持新旧 scope 双读；历史 Agent/业务表数据已通过单事务脚本迁移，迁移后旧值计数为 0
- `wanlv-back` 字符串今后只允许出现在归档说明、迁移历史和 legacy alias 配置中

## 5.2 基础平台模块

### `controller/UserController.java`

- 状态：`迁移到 python-back`
- 优先级：`P0`
- 原因：认证、用户、管理员是 Python back 的第一批基础能力

### `service/UserService.java`
### `service/impl/UserServiceImpl.java`
### `mapper/SysAdminUserMapper.java`
### `mapper/SysNormalUserMapper.java`
### `pojo/entity/SysAdminUser.java`
### `pojo/entity/SysNormalUser.java`
### 用户相关 DTO/VO`

- 状态：`迁移到 python-back`
- 优先级：`P0`
- 原因：同上

### `config/JwtProperties.java`
### `utils/JwtUtil.java`
### `utils/AuthUtil.java`
### `utils/IdentityUtil.java`
### `interceptor/JwtAuthenticationInterceptor.java`
### `config/WebMvcConfig.java`

- 状态：`迁移到 python-back`
- 优先级：`P0`
- 原因：认证与权限框架是 Python back 的基础设施

### `handler/GlobalExceptionHandler.java`
### `exception/BaseException.java`
### `result/Result.java`
### `result/PageResult.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：统一异常和响应壳需要在 Python back 重建

---

## 5.3 用户画像模块

### `controller/UserDigitalProfileController.java`
### `service/UserDigitalProfileService.java`
### `service/impl/UserDigitalProfileServiceImpl.java`
### `mapper/UserDigitalProfileMapper.java`
### `pojo/entity/UserDigitalProfile.java`
### `pojo/vo/UserDigitalProfileVO.java`

- 状态：`迁移到 python-back`
- 优先级：`P0`
- 原因：用户画像是业务主数据，应由业务后端持有

---

## 5.4 地图与旅游基础数据模块

### `controller/MapController.java`
### `service/MapService.java`
### `service/impl/MapServiceImpl.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：地图、景区、景点、路线是旅游核心域

### 相关 mapper / entity / dto / vo`

- 包含：
  - `ScenicArea*`
  - `ScenicSpot*`
  - `ScenicGeoFeature*`
  - `TourRoute*`
  - `TourRouteGeo*`
  - `TourRouteSpot*`
  - `AgentRouteGeo*`
  - `MapInteractionLog*`
- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：这些都属于旅游业务主数据或结果数据

---

## 5.5 预约交易模块

### `controller/SpotReservationController.java`
### `service/SpotReservationService.java`
### `service/impl/SpotReservationServiceImpl.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：预约模块是典型旅游交易域

### 相关 mapper / entity / dto / vo`

- 包含：
  - `SpotReservationRule*`
  - `SpotReservationSlot*`
  - `SpotReservationOrder*`
  - `SpotReservationVisitor*`
  - `AgentReservation*`
  - `ReservationDashboardVO`
- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：同上

### `task/SpotReservationExpireScheduleTask.java`

- 状态：`迁移到 python-back`
- 优先级：`P2`
- 原因：预约生命周期调度也属于业务后端

---

## 5.6 Chat 与 Agent 协同模块

### `controller/ChatController.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：未来 Python back 仍需要作为前端与 Agent 的协调层

### `service/ChatService.java`
### `service/impl/ChatServiceImpl.java`

- 状态：`迁移到 python-back`
- 优先级：`P0`
- 原因：这是未来 Python back 与 Agent 协作的关键协调层

### `utils/AgentChatHttpUtil.java`

- 状态：`迁移到 python-back`
- 优先级：`P0`
- 原因：未来需要在 Python back 中重建为调用 agent-service 的 gateway/client

### `utils/AgentRequestContextResolver.java`
### `pojo/dto/AgentRequestContextDTO.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：这是 Python back 向 Agent 传递上下文的关键能力
- 注意：
  - 字段需要后续去旅游专属化审查

### `pojo/dto/AgentChatRequestDTO.java`
### `pojo/vo/AgentChatResponseVO.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：是业务后端和 Agent 协同协议的一部分

### `pojo/dto/SessionAnalysisTriggerDTO.java`
### `pojo/dto/AgentSessionAnalysisRequestDTO.java`
### `pojo/vo/AgentSessionAnalysisVO.java`
### `pojo/vo/AgentSessionAnalysisResponseVO.java`
### `pojo/vo/SessionAnalysisBatchVO.java`
### `pojo/vo/SessionAnalysisBatchItemVO.java`

- 状态：`迁移到 python-back`
- 优先级：`P1`
- 原因：业务侧需要承接分析结果查询与管理接口

### `task/SessionAnalysisScheduleTask.java`

- 状态：`迁移到 python-back`
- 优先级：`P2`
- 原因：业务侧调度分析任务应回到 Python back

---

## 5.7 内部与运维辅助模块

### `controller/InternalSchemaController.java`
### `service/InternalSchemaService.java`
### `service/impl/InternalSchemaServiceImpl.java`
### `bootstrap/BackendSchemaBootstrap.java`

- 状态：`待复核`
- 优先级：`P2`
- 原因：
  - 如果 Python back 仍需要内部 schema 自检能力，则重建
  - 如果仅为 Java 时代过渡工具，可迁移后删除

### `config/InternalApiProperties.java`
### `interceptor/InternalApiInterceptor.java`

- 状态：`迁移到 python-back`
- 优先级：`P2`
- 原因：内部接口保护机制仍可能需要

### `context/BaseContext.java`

- 状态：`迁移到 python-back`
- 优先级：`P2`
- 原因：如果 Python back 也保留请求上下文承载，则重建等价机制

---

## 6. `python-back` 新增模块归属清单

本节记录迁移过程中已经在 `python-back` 新增或接管的模块，避免只盘点旧代码、不记录新归属。

### `python-back/app/api/routes/knowledge.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：知识内容入口属于业务后端，Agent 只负责检索和训练
- 当前进展：
  - 已提供 `GET /api/v1/knowledge/documents`
  - 已提供 `POST /api/v1/knowledge/documents`，超级管理员保存/覆盖知识文档
  - 已提供 `DELETE /api/v1/knowledge/documents/{filename}`，超级管理员删除知识文档
  - 已提供 `POST /api/v1/knowledge/train`，超级管理员从业务后端触发 Agent 训练
  - 已验证未登录写入/训练返回 401，超级管理员可保存/删除文档
  - 已验证 Agent 训练失败时由 `python-back` 返回 502 并保留原始错误详情
  - 已验证 Chroma runtime 目录修复后，超级管理员触发训练返回 200，Agent 返回 `知识库训练完成。`

### `python-back/app/services/knowledge_service.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：知识文档读取与后续管理逻辑属于业务后端
- 当前进展：
  - 当前通过 `KnowledgeRepository` 从 `knowledge_content_document` 正式内容表读取文本知识文档
  - `WANLV_KNOWLEDGE_DIR` 仅用于首次幂等导入已有 3 份迁移种子
  - 已支持安全文件名、允许类型、空内容校验
  - 已支持数据库 upsert、软删除和触发 Agent 训练
  - HTTP 保存/列表/删除/训练 smoke 已通过

### `python-back/app/repositories/knowledge_repository.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：正式知识内容持久化访问层
- 当前进展：
  - 已支持有效文档列表、幂等迁移插入、按文件名 upsert 和软删除

### `python-back/app/domain/knowledge/schemas.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：知识文档 VO 是业务后端向 Agent 暴露内容的协议
- 当前进展：
  - 已包含文档列表、保存请求、变更结果和训练触发结果 schema

### `python-back/app/api/routes/agent.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：前端与业务后端应通过 `python-back` 访问 Agent 能力
- 当前进展：
  - 已提供 `POST /api/v1/agent/chat`，兼容前端 `agentChatApi(...)`
  - 已提供 `POST /api/v1/agent/session/bind`，作为通用 session binding 主入口
  - 已保留 `POST /api/v1/agent/session/scenic-area/bind`，兼容旧 `bindSessionScenicAreaApi(...)`
  - 已提供 session-analysis 查询、触发、报告、统计入口
  - `/agent/chat` 已验证可经 `python-back` 打到 Agent，当前端到端 500 来自 Agent 模型侧 `Connection error.`
  - `/agent/session/scenic-area/bind` 已验证返回 200

### `python-back/app/services/agent_gateway_service.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：业务后端作为前端访问 Agent 的统一网关，负责字段兼容和默认上下文补齐
- 当前进展：
  - 已支持 camelCase 前端请求到 snake_case Agent 请求映射
  - 已支持 Agent chat 响应归一化为 `answer/sessionId/detectedScenicAreaId` 等前端字段
  - 已支持通用 session binding 请求映射与响应归一化
  - 已支持旧景区绑定请求转换到通用 `binding_type=scenic_area`

### `python-back/app/domain/report/schemas.py`

- 状态：`保留在 python-back`
- 优先级：`P1`
- 原因：承载 Agent 相关业务入口的请求/响应协议
- 当前进展：
  - 已新增 `AgentChatRequest` / `AgentChatVO`
  - 已新增 `SessionBindingRequest` / `SessionBindingVO`
  - 已新增 `SessionScenicAreaBindRequest` / `SessionScenicAreaBindVO`

### `python-back/knowledge-data/*`

- 状态：`迁移种子保留`
- 优先级：`P1`
- 原因：当前作为业务侧知识内容目录，承接从 `wanlv-agent/data/*` 迁出的文本资产
- 当前进展：
  - 3 个现有知识文本已导入 `knowledge_content_document`
  - 当前仅作为新环境首次启动时的幂等迁移种子，不再是运行时事实源

---

## 7. `wanlv-web` 模块清单

## 7.1 整体判断

`wanlv-web` 不做职责迁移，只做接口承接切换。

状态：

- `前端保留`

---

## 7.2 API 封装层

### `src/api/user.js`
### `src/api/reservation.js`
### `src/api/map.js`
### `src/api/chat.js`
### `src/api/knowledge.js`

- 状态：`前端保留`
- 优先级：`P1`
- 原因：前端调用层继续保留
- 当前进展：
  - `.env` 与 `.env.local` 已指向 `http://127.0.0.1:8081/api/v1`
  - `src/api/user.js`、`src/api/reservation.js`、`src/api/map.js` 大部分调用已可由 `python-back` 承接
  - `src/api/chat.js` 的 `agentChatApi(...)` 已由 `python-back` 新增 `/agent/chat` 兼容承接
  - `src/api/chat.js` 已新增 `bindSessionApi(...)` 调用 `/agent/session/bind`
  - `src/api/chat.js` 的旧 `bindSessionScenicAreaApi(...)` 已删除；页面直接调用 `bindSessionApi(...)`
  - `src/api/knowledge.js` 已从旧 `/knowledge/upload` 切到 `/knowledge/documents` 文本保存协议，保留原 `uploadKnowledgeFilesApi(...)` 方法名
  - `KnowledgeWorkspace.vue` 已切换为 txt/md 文本知识文档保存，训练继续走 `/knowledge/train`
  - `wanlv-web/README.md` 环境变量示例已同步为 `python-back` 默认地址
  - 前端用户、预约、地图、Agent、知识主要请求入口已对齐 `python-back` 路由
  - Vite `loadEnv` 已验证默认请求目标可展开为 `http://127.0.0.1:8081/api/v1`
  - 前端 dev server 已用最新 `.env` 重启到 `http://127.0.0.1:5173`
  - 页面级联调已覆盖用户端游客首页、导游地图、景点预约、智能问答入口
  - 页面级联调已覆盖管理端预约运营大屏、地图业务控制台、预约管理、日报管理、知识库管理、管理员列表、普通用户列表
  - `src/router/index.js` 路由守卫已从旧 `next(...)` 回调写法切到返回式写法，减少 Vue Router 联调噪音
  - `UserIndex.vue` 已修复 Naive UI `n-tag color` 类型警告
  - 知识文档写入 smoke 已通过：保存临时 `.md`、触发训练、删除临时文档后回到 3 个正式文档
  - 地图交互日志写入 smoke 已通过：`POST /map/interaction-logs` 返回日志 id
  - `POST /agent/chat` 已再次复测，当前 500 仍来自 Agent 模型侧 `Connection error.`
  - `npm run build` 已验证通过
- 后续动作：
  - 尽量保持函数签名不变
  - 底层请求逐步切到 `python-back`
  - [x] Agent 模型服务可用后，聊天发送动作 HTTP 与页面端到端 200 已于 2026-07-13 复测通过
  - 补充写入类联调：地图新增/编辑、预约规则/时段新增
  - 预约规则/时段新增缺少直接删除接口，建议放到测试库或补充清理策略后再做

---

## 7.3 页面模块

以下目录整体保留：

- `src/views/auth/*`
- `src/views/user/*`
- `src/views/reservation/*`
- `src/views/map/*`
- `src/views/chat/*`
- `src/views/report/*`
- `src/views/home/*`
- `src/views/overview/*`
- `src/layout/*`
- `src/router/*`
- `src/stores/*`
- `src/utils/*`
- `src/composables/*`

状态：

- `前端保留`

说明：

- 页面结构和组件保留
- 只在后端接口变动时做适配

---

## 8. 当前收尾执行焦点

初始 P0 搬迁任务已经完成主体实施，当前不再以创建工程和迁移认证模块为执行入口。收尾顺序如下：

### 当前顺序

1. E2 管理端预约运营大屏页面级验证（已完成）
2. D 地图/路线 parity、真实数据库与写入流程验证（已完成）
3. H 聊天端到端和预约写入流程验证（已完成）
4. G4 知识内容持久化与生产部署收口（已完成）
5. G3/G5 Agent manifest、景区识别和旅游上下文进一步解耦（已完成）
6. I2 旧 scenic bind 与兼容导出结构清理（已完成）
7. I1 Java back 归档和历史 `app_code` 命名方案（已完成）

### 当前执行项

- [x] 管理端预约运营大屏从登录、页面加载到关键统计组件均通过 `python-back` 正常运行
- [x] 大屏刷新后核心指标区域保持可见，浏览器控制台无 error/warn
- [x] D 阶段路线 Geo parity 修正和真实数据库生成验证完成
- [x] 管理端景区新增、编辑、删除闭环完成，测试数据已清理
- [x] H 阶段聊天端到端与预约写入流程验证完成
- [x] H 聊天 HTTP 与普通用户页面端到端验证完成
- [x] H 预约规则/时段写入流程与测试数据清理策略完成，测试记录无残留
- [x] G4 数据库持久化、生产 Chroma 配置、fallback 关闭与本地内容归档完成
- [x] G3/G5 Agent manifest、景区识别与旅游上下文进一步解耦完成
- [x] I2 旧 scenic bind 路由、DTO/VO 与兼容结构清理完成
- [x] I1 Java back 原位只读归档、app code 双读与历史数据迁移完成

---

## 9. 本步骤完成判定

当下面三件事成立时，蓝图第一步算完成：

1. 当前仓库主要目录已被标注归属
2. 高优先级耦合模块已识别
3. 下一步可以直接开始创建 `python-back` 或开始拆 P0 模块

当前结论：

- 以上三项已满足
- 蓝图第一步“当前仓库模块搬迁清单”已完成
