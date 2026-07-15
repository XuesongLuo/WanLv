# Wanlv-Agent 项目说明

## 项目概览

`Wanlv-Agent` 是面向文旅景区服务场景的智能客服 Agent 项目。项目基于 LangChain Agent、FastAPI、Chroma 向量库和 OpenAI 兼容模型接口构建，主要用于承接后端传入的用户咨询，并结合景区知识库、用户上下文、预约接口、路线接口和会话分析能力生成结构化服务结果。

当前项目提供两个入口：

- `api_server.py`：FastAPI 服务入口，供后端调用，支持聊天、会话分析、知识库文档上传与训练。
- `app.py`：Streamlit 本地调试入口，支持简单聊天和知识库文件上传处理。

## 核心能力

- **景区知识问答**：通过 Chroma 检索 `data/` 目录下已向量化的 `txt`、`pdf` 文件，再由大模型基于参考资料总结回复。
- **动态提示词加载**：根据用户问题关键字动态拼接 `prompts/modules/` 下的提示词模块，减少无关提示词干扰。
- **相对时间处理**：通过 `get_current_datetime` 工具返回中国时区当前日期、时间、星期和时区，辅助处理“今天”“明天”“周末”等表达。
- **景点预约工具**：支持可预约景点搜索、可预约景点列表、时段匹配、订单创建、近期订单查询、时段推荐和取消预约。
- **定制路线工具**：根据当前用户、景区名称和已排序景点名称列表，调用后端地图接口生成并保存路线轨迹。
- **用户上下文注入**：`/chat` 会把当前用户 ID、用户名、会话 ID、景区 ID、昵称、年龄、性别和用户画像补充给 Agent。
- **聊天历史与摘要**：通过 MySQL 和 `SQLChatMessageHistory` 保存多轮会话，并按 `summary_frequency` 配置压缩为摘要。
- **会话分析**：`/analyze-session` 接收后端传入的消息列表，优先使用大模型结构化分析，失败时回退到规则分析。
- **景区识别占位**：`service/scenic_area_service.py` 当前只保留稳定接口，不再主动发起额外景区识别请求。

## 技术栈

- Python 3.10+
- FastAPI / Uvicorn
- Streamlit
- LangChain / LangGraph Middleware
- Pydantic
- Chroma / `langchain_chroma`
- MySQL / PyMySQL / `SQLChatMessageHistory`
- HTTPX
- PyYAML
- OpenAI 兼容 Chat 接口，例如 DeepSeek API、LM Studio 本地模型等
- 本地 HuggingFace / sentence-transformers Embedding

## 目录结构

```text
Wanlv-Agent/
├── agent/                         # Agent 核心模块
│   ├── react_agent.py             # ReactAgent 封装，注册模型、工具、中间件和历史管理
│   └── tools/                     # LangChain 工具函数
│       ├── agent_tools.py         # RAG 检索总结、当前时间工具
│       ├── agentRoute_tools.py    # 定制路线工具
│       ├── spotReservation_tools.py # 景点预约工具
│       └── middleware.py          # 工具监控、模型调用日志、动态提示词切换
├── config/                        # YAML 配置
│   ├── agent.yml                  # 后端地址、接口前缀、外部数据路径
│   ├── chroma.yml                 # Chroma 向量库和文档切分配置
│   ├── mysql.yml                  # MySQL 聊天历史配置
│   ├── prompts.yml                # 提示词路径、模块关键字和优先级
│   └── rag.yml                    # Chat/Embedding 模型、历史摘要配置
├── data/                          # 知识库原始文件
│   └── external/                  # 外部数据文件
├── model/
│   └── factory.py                 # ChatOpenAI 和 OpenAIEmbeddings 工厂
├── pojo/                          # DTO、VO、Entity 数据对象
│   ├── dto/
│   ├── entity/
│   └── vo/
├── prompts/                       # Markdown 提示词
│   ├── base.md                    # 基础系统提示词
│   ├── rag_summarize.md           # RAG 总结提示词
│   ├── session_analysis.md        # 会话分析提示词
│   └── modules/                   # 按场景动态加载的提示词模块
├── rag/                           # RAG 服务
│   ├── rag_service.py             # 检索资料并调用模型总结
│   └── vector_store.py            # 文档加载、切分、向量化和持久化
├── service/                       # API 编排服务
│   ├── agent_capability_service.py # 构造上下文并调用 Agent
│   ├── scenic_area_service.py     # 景区识别占位组件
│   └── session_analysis_service.py # 会话分析服务
├── utils/                         # 配置、文件、日志、HTTP、提示词等通用工具
├── api_server.py                  # FastAPI 服务入口
├── app.py                         # Streamlit 本地调试入口
└── README.MD
```

## 配置说明

### `config/rag.yml`

用于配置对话模型、向量模型和历史摘要策略。

```yaml
chat_model_name: "deepseek-chat"
chat_model_base_url: "https://api.deepseek.com"
chat_model_api_key: "你的 API Key"

embedding_provider: "local_huggingface"
embedding_model_name: "BAAI/bge-small-zh-v1.5"
embedding_model_base_url: "http://localhost:1234/v1"
embedding_model_api_key: "None"
check_embedding_ctx_length: False
tiktoken_enabled: True
embedding_model_kwargs:
  device: "cpu"
embedding_encode_kwargs:
  normalize_embeddings: True

is_history: True
summary_frequency: 4
```

注意：`chat_model_api_key`、`embedding_model_api_key`、`config/mysql.yml` 中的账号密码都属于敏感配置，提交前请确认没有真实生产密钥。
如果 `embedding_provider` 使用 `local_huggingface`，则需要额外安装 `sentence-transformers`。

### `config/chroma.yml`

用于配置知识库向量化和检索参数。

```yaml
collection_name: agent
persist_directory: chroma_db
k: 3
data_path: data
md5_hex_store: md5.text
allow_knowledge_file_type: ["txt","pdf"]
chunk_size: 700
chunk_overlap: 100
separators: ["\n\n", "\n", ".", "!", "?", "。", "！", "？", " ", ""]
```

`md5.text` 用于记录已处理文件的 MD5，避免重复向量化。

### `config/prompts.yml`

用于配置基础提示词、RAG 提示词、会话分析提示词和动态模块。

```yaml
rag_summarize_prompt_path: prompts/rag_summarize.md
session_analysis_prompt_path: prompts/session_analysis.md
system_prompt:
  base_prompt_path: prompts/base.md
  default_modules:
    - rag_qa
  modules:
    rag_qa:
      path: prompts/modules/rag_qa.md
      priority: 10
      keywords:
        - 景点
        - 介绍
    reservation:
      path: prompts/modules/reservation.md
      priority: 20
      keywords:
        - 预约
        - 下单
    route_recommend:
      path: prompts/modules/route_recommend.md
      priority: 30
      keywords:
        - 路线
        - 规划
    time:
      path: prompts/modules/time.md
      priority: 80
      keywords:
        - 今天
        - 明天
```

动态提示词选择逻辑在 `utils/prompt_loader.py` 中：

- 命中模块关键字时加载对应模块。
- 路线推荐会自动补充 `rag_qa` 模块，避免只依赖模型常识规划路线。
- 未命中任何模块时加载 `default_modules`。
- 最终按 `priority` 从小到大排序拼接。

### `config/agent.yml`

用于配置业务后端地址和接口前缀。

```yaml
external_data_path: data/external/records.csv

backend:
  base_url: "http://127.0.0.1:8081/api/v1"
  timeout: 10

backend_api_prefix:
  reservation: "/reservation/agent"
  route: "/map/agent"
```

预约工具和路线工具会通过 `utils/http_request_tool.py` 统一发起 HTTP JSON 请求。

### `config/mysql.yml`

用于配置聊天历史数据库。

```yaml
mysql_host: 127.0.0.1
mysql_port: 3306
mysql_user: root
mysql_password: root
mysql_database: wanlv
```

## API 接口

### 健康检查

```http
GET /health
```

响应：

```json
{
  "status": "ok"
}
```

### 智能问答

```http
POST /chat
```

请求体字段来自 `AgentChatRequestDTO`：

```json
{
  "query": "我想明天带老人去灵山胜境玩，一日游怎么安排？",
  "session_id": "session-001",
  "user_name": "zhangsan",
  "user_id": 1001,
  "scenic_area_id": 1,
  "user_nickname": "张三",
  "age": 35,
  "gender": "男",
  "message_type": "text",
  "voice_text": null,
  "user_profile": {
    "interestTags": ["亲子", "拍照"],
    "travelStyle": "轻松游"
  }
}
```

说明：

- `voice_text` 有值时优先作为实际问题。
- `scenic_area_id` 有值时，服务会建议当前会话按 `SCENIC_SERVICE` 场景处理。
- `user_profile` 只作为个性化参考，不会要求 Agent 直接向用户展示完整画像字段。

响应体字段来自 `AgentChatResponseVO`：

```json
{
  "code": 200,
  "message": "请求成功",
  "response": "Agent 回复内容",
  "detected_scenic_area_id": 1,
  "detected_scenic_area_name": null,
  "detection_confidence": null,
  "need_scenic_area_confirm": false,
  "session_type_suggestion": "SCENIC_SERVICE"
}
```

### 会话分析

```http
POST /analyze-session
```

请求体字段来自 `AgentSessionAnalysisRequestDTO`：

```json
{
  "user_id": 1001,
  "report_date": "2026-05-21",
  "session_id": "session-001",
  "scenic_area_id": 1,
  "session_type": "SCENIC_SERVICE",
  "messages": [
    {
      "role": "user",
      "content": "明天带老人去玩，路线不要太累。"
    },
    {
      "role": "assistant",
      "content": "可以安排轻松的一日游路线。"
    }
  ]
}
```

响应体包含：

- `summary`：会话摘要。
- `overall_sentiment`：`positive`、`neutral` 或 `negative`。
- `sentiment_score`：0 到 100 的情绪分值。
- `focus_topics`：核心关注主题。
- `interest_tags`：用于用户画像沉淀的标签。
- `service_suggestions`：后续服务建议。
- `knowledge_gap_points`：当前缺失的重要信息。

### 清空会话历史

```http
POST /clear-history?session_id=session-001
```

用于清空指定会话在 MySQL 中保存的历史记录。

### 上传知识库文档

```http
POST /knowledge/upload
Content-Type: multipart/form-data
```

表单字段：

- `files`：知识库文档文件列表，支持的文件类型由 `config/chroma.yml` 中的 `allow_knowledge_file_type` 配置决定，当前默认支持 `txt`、`pdf`。

示例：

```bash
curl -X POST "http://localhost:8000/knowledge/upload" \
  -F "files=@./data/景区介绍.txt" \
  -F "files=@./data/游览指南.pdf"
```

响应示例：

```json
{
  "code": 200,
  "message": "知识库文档上传成功",
  "saved_files": ["景区介绍.txt", "游览指南.pdf"],
  "rejected_files": []
}
```

说明：

- 上传文件会保存到 `config/chroma.yml` 中 `data_path` 指定的目录。
- 服务端会过滤不在允许类型内的文件，并返回到 `rejected_files`。

### 训练知识库

```http
POST /knowledge/train
```

用于处理 `data_path` 目录中的知识库文档，调用现有向量化逻辑写入 Chroma 向量库。该接口会使用 `md5.text` 去重，已经处理过且内容未变化的文档会跳过。

示例：

```bash
curl -X POST "http://localhost:8000/knowledge/train"
```

响应示例：

```json
{
  "code": 200,
  "message": "知识库训练完成"
}
```

## Agent 工具

### 通用工具

- `rag_summarize`：从 Chroma 向量库检索参考资料，并基于 `prompts/rag_summarize.md` 总结回答。
- `get_current_datetime`：返回 `Asia/Shanghai` 当前日期、时间、星期和时区。

### 景点预约工具

- `search_reservation_spots`：根据景点名称关键词搜索可预约景点。
- `list_enabled_reservation_spots`：查询已开启预约的景点列表。
- `match_reservation_slot`：查询指定日期和目标时间附近的可预约时段。
- `create_agent_reservation_order`：创建景点预约订单。
- `list_recent_reservation_orders`：查询当前用户近期预约订单。
- `recommend_reservation_slots`：推荐可预约时段。
- `cancel_agent_reservation_order`：取消景点预约订单。

预约规则重点：

- 普通景点介绍、开放时间、演出信息、路线咨询应优先使用 `rag_summarize`，不要误调用预约工具。
- 用户明确说出景点名称时，预约前优先调用 `search_reservation_spots`。
- 用户只说明景区、没有明确景点名称时，优先调用 `list_enabled_reservation_spots`。
- 创建订单前必须通过 `match_reservation_slot` 获取有效 `slotId`。
- 本人 1 人预约时 `visitors` 可以不传，由后端使用当前账号实名信息。
- 多人预约时必须传 `visitors`，每位入园人包含 `realName`、`idCardNo`、`booker`，且只能一位 `booker=true`。
- 取消预约但用户没有提供预约编号时，应先调用 `list_recent_reservation_orders` 辅助定位，并在多条候选时让用户确认。

### 定制路线工具

- `generate_agent_route_geo`：生成并保存定制化游览路线轨迹。

路线规则重点：

- `userId` 使用 `/chat` 附加上下文中的当前用户 ID。
- `scenicName` 为景区名称。
- `spotNames` 是已排好序的景点名称数组，至少 2 个景点。
- 普通路线建议应先通过 `rag_summarize` 或对话确认游玩顺序，再调用本工具保存路线轨迹。
- 后端成功时通常只返回 `data=true`，不返回完整 GeoJSON。

## 运行与初始化

### 1. 首次运行（还没有虚拟环境）

建议使用 Python 3.11，并在 `wanlv-agent/` 目录中执行以下 Windows PowerShell 命令：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` 中的 Chroma、MD5 和工具 manifest 缓存路径默认位于 `wanlv-agent/` 目录内，并以项目根目录为基准解析。

安装完成后启动 FastAPI 服务：

```powershell
python api_server.py
```

默认服务地址为 `http://127.0.0.1:8000`，健康检查地址为 `http://127.0.0.1:8000/health`。

### 2. 已有虚拟环境（日常启动）

激活已有虚拟环境后启动：

```powershell
.\.venv\Scripts\Activate.ps1
python api_server.py
```

也可以不激活虚拟环境，直接使用其中的 Python：

```powershell
.\.venv\Scripts\python.exe api_server.py
```

按 `Ctrl+C` 停止服务。

如果修改了 `requirements.txt`，请在启动前重新同步依赖：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```



### 3. 准备外部依赖

- 启动 MySQL，并确认 `config/mysql.yml` 连接可用。
- 准备 OpenAI 兼容 Chat 模型服务，并在 `config/rag.yml` 中配置。
- 如果使用 `embedding_provider: "local_huggingface"`，首次运行会自动下载本地 embedding 模型。
- 如果使用 `embedding_provider: "openai_compatible"`，需要准备 OpenAI 兼容 Embedding 模型服务，并在 `config/rag.yml` 中配置。
- 如需使用预约或路线工具，启动业务后端服务，并确认 `config/agent.yml` 的 `backend.base_url` 可访问。

### 4. 初始化知识库

Agent 每次启动时都会检查当前 Embedding 配置对应的 Chroma collection。若 `count` 大于 `0`，会直接使用已有向量数据；若 `count` 等于 `0`，会自动执行一次增量训练。检查完成后会预加载 Embedding 模型与 Chroma 检索器，避免第一次知识问答承担模型冷启动时间。预加载会增加 Agent 启动时间和基础内存占用。训练或预加载失败不会阻止 Agent 启动，错误原因会写入 `logs/`。

当前 `config/chroma.yml` 的知识源为 `backend`，自动训练会从 `python-back` 的 `/api/v1/knowledge/documents` 获取文档，因此首次启动前建议先启动 `python-back`。

也可以随时通过接口手动触发增量训练：

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/knowledge/train
```

或者在 `wanlv-agent/` 目录直接运行训练模块：

```powershell
.\.venv\Scripts\python.exe -m rag.vector_store
```

训练使用 MD5 记录跳过内容未变化的知识文档，不会在每次启动时重复写入相同内容。

检查当前实际使用的 Chroma collection 和向量数量：

```powershell
.\.venv\Scripts\python.exe -c "from utils.vector_bootstrap import get_active_vector_collection_state; print(get_active_vector_collection_state())"
```

服务启动后也可以通过状态接口检查：

```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:8000/knowledge/status
```

景区介绍、位置、历史、开放时间、演艺、门票、规模参数和路线推荐等知识问题，会在进入主模型前由代码强制查询 Chroma。检索日志包含 query、collection、collection count、召回数量、来源和内容预览，可通过 `[RAG retrieval]` 关键字定位。

如果已经启动 FastAPI 服务，也可以先调用 `POST /knowledge/upload` 上传文档，再调用 `POST /knowledge/train` 完成向量化训练。

### 5. 启动 Streamlit 调试页面

```bash
streamlit run app.py
```

默认访问：

```text
http://localhost:8501
```

## 开发扩展

### 新增 Agent 工具

1. 在 `agent/tools/` 下新增或修改工具函数，并使用 `@tool` 装饰。
2. 如果参数较复杂，优先在 `pojo/dto/` 中定义 DTO 进行清洗和校验。
3. 如果需要统一响应结构，优先在 `pojo/vo/` 中定义 VO。
4. 在 `agent/react_agent.py` 的 `tools` 列表中注册新工具。
5. 如工具需要额外提示词规则，在 `prompts/modules/` 和 `config/prompts.yml` 中同步补充。

### 新增提示词场景

1. 在 `prompts/modules/` 下新增 Markdown 模块。
2. 在 `config/prompts.yml` 的 `system_prompt.modules` 中配置 `path`、`priority` 和 `keywords`。
3. 需要作为兜底能力时，加入 `system_prompt.default_modules`。

### 调整模型

- 对话模型和向量模型统一通过 `model/factory.py` 创建。
- 当前默认使用 `local_huggingface` 作为向量化方案，底层依赖 `sentence-transformers`。
- 如果需要切回 LM Studio 一类 OpenAI 兼容接口，可把 `embedding_provider` 改回 `openai_compatible`。

## 注意事项

1. 项目文件使用 UTF-8 编码，修改中文注释、提示词和文档时不要改变编码。
2. 配置文件可能包含密钥、密码或内网地址，提交前请检查敏感信息。
3. `chroma_db/` 是向量库持久化目录，知识库文件变化后需要重新向量化。
4. `logs/` 会持续写入日志，开发环境可定期清理。
5. `__pycache__/`、`.idea/`、本地日志和本地向量库变更通常不需要提交。
6. 后端接口联调失败时，优先检查 `config/agent.yml` 的 `backend.base_url`、接口前缀和业务后端是否启动。
