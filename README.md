# WanLvSystem 万旅文旅智能服务系统

WanLvSystem 是一个面向景区导览、知识问答、地图路线、景点预约和数字人交互的
完整项目。当前主业务后端已经从 Java 迁移到 FastAPI，系统由业务后端、Agent、
Web 前端和数字人服务共同组成。

## 项目组成

| 目录 | 作用 | 默认端口 |
| --- | --- | ---: |
| `python-back/` | FastAPI 主业务后端，负责用户、地图、预约、知识文档和业务数据库 | 8081 |
| `wanlv-agent/` | 智能客服 Agent，负责大模型对话、Chroma RAG、工具调用和会话分析 | 8000 |
| `wanlv-web/` | Vue 3 Web 前端 | 5173 |
| `Wanlv-livetalking/` | Wav2Lip 数字人服务 | 男 8010 / 女 8011 |
| `wanlv-back/` | 已归档的原 Java 后端；仍保留完整建表 SQL，不再启动 | — |
| `knowledge-data/` | 项目级知识资料 | — |
| `scripts/` | 数据迁移和维护脚本 | — |

```mermaid
flowchart LR
    User["浏览器 / 用户"] --> Web["wanlv-web :5173"]
    Web --> Back["python-back :8081"]
    Web --> Agent["wanlv-agent :8000"]
    Web --> Human["数字人 :8010 / :8011"]
    Agent --> Back
    Back --> MySQL["MySQL / wanlv"]
    Agent --> Chroma["Chroma 向量库"]
    Agent --> Model["对话模型 / Embedding 模型"]
    Back --> Knowledge["知识文档"]
    Agent -->|"首次训练或增量同步"| Knowledge
```

## 环境要求

- Windows PowerShell
- Python 3.11（`python-back` 和 `wanlv-agent` 分别使用自己的 `.venv`）
- MySQL 8.x
- Node.js 18 或更高版本
- pnpm（推荐）或 npm
- 数字人所需的 Python、PyTorch、模型和显卡环境请参考
  [`Wanlv-livetalking/README.md`](Wanlv-livetalking/README.md)

## 推荐启动顺序

虽然 `python-back` 和 `wanlv-agent` 可以独立启动，但全新环境建议采用以下顺序：

1. 启动 MySQL。
2. 初始化并启动 `python-back`。
3. 启动 `wanlv-agent`，让 Agent 从业务后端加载知识文档并预热 Chroma。
4. 启动 `wanlv-web`。
5. 按需启动男或女数字人服务。

下面的命令默认项目路径为：

```text
D:\CoWorkProjects\WanLvSystem
```

如果项目放在其他位置，请替换各条 `cd` 命令中的路径。

## 一、启动业务后端 python-back

### 首次安装

```powershell
cd D:\CoWorkProjects\WanLvSystem\python-back
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

编辑 `python-back/.env`，填写本机 MySQL 地址、账号和密码。首次自动建库需要该
账号具有 `CREATE DATABASE`、`CREATE TABLE` 和 `ALTER TABLE` 权限。

### 新电脑可选：导入精选景区数据

希望新数据库直接包含可用景区、景点、道路、路线和预约规则时，执行一次：

```powershell
.\.venv\Scripts\python.exe -m app.db.seed_import
```

该命令会自动创建 `wanlv` 数据库和全部 21 张表，然后导入 50 条精选基础数据。
重复运行只会跳过已有记录，不会覆盖已经修改的数据。它不会导入测试景区、旧
账号、手机号、聊天记录、订单、游客信息或过期预约时段。

精简数据说明见
[`python-back/docs/sql-seed-curation.md`](python-back/docs/sql-seed-curation.md)。

### 启动后端

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8081 --reload
```

服务地址：

- 后端首页：<http://127.0.0.1:8081>
- API 前缀：<http://127.0.0.1:8081/api/v1>
- Swagger 文档：<http://127.0.0.1:8081/docs>
- 健康检查：<http://127.0.0.1:8081/api/v1/health>
- 就绪检查：<http://127.0.0.1:8081/api/v1/ready>

启动时会自动创建 `.env` 中 `MYSQL_DB` 指定的数据库，默认是 `wanlv`，并创建：

- 原 Java 系统的 19 张完整业务表；
- `session_analysis_report`；
- `knowledge_content_document`。

默认建表 SQL 位于
`wanlv-back/src/main/resources/sql/wanlv.sql`。虽然 Java 后端已经归档，但不要
删除这个 SQL 文件。如果单独部署 `python-back`，需要同时携带该 SQL，并通过
`WANLV_LEGACY_SCHEMA_PATH` 指向它的新位置。

更详细说明见 [`python-back/README.md`](python-back/README.md)。

## 二、启动智能 Agent

另开一个 PowerShell 终端。

### 首次安装

```powershell
cd D:\CoWorkProjects\WanLvSystem\wanlv-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

根据本机环境检查 `wanlv-agent/.env` 以及 `config/` 下的模型、MySQL、后端和
Chroma 配置。如果使用本地 Hugging Face Embedding，首次运行可能需要下载模型，
因此第一次启动会明显更慢。

### 启动 Agent

```powershell
.\.venv\Scripts\python.exe api_server.py
```

服务地址：

- Agent：<http://127.0.0.1:8000>
- 健康检查：<http://127.0.0.1:8000/health>
- 知识库状态：<http://127.0.0.1:8000/knowledge/status>

Agent 每次启动都会检查当前 Embedding 配置对应的 Chroma collection：

- `count > 0`：直接使用现有向量数据；
- `count = 0`：自动从 `python-back` 获取知识文档并执行增量训练；
- 检查完成后预加载 Embedding 模型和 Chroma 检索器，降低第一次问答延迟。

手动触发增量训练：

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/knowledge/train
```

检查当前 collection 和向量数量：

```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:8000/knowledge/status
```

日志中出现 `[RAG retrieval]`，并包含 collection、collection count、召回数量、
来源和内容预览时，表示本次知识问题实际执行了 Chroma 检索。

如果 `python-back` 暂不可用，Agent 会尝试使用最近一次成功缓存的外部工具
manifest。全新环境没有缓存时，核心聊天仍可启动，但预约和路线工具需要等待
`python-back` 可用。

更详细说明见 [`wanlv-agent/README.MD`](wanlv-agent/README.MD)。

## 三、启动 Web 前端

另开一个 PowerShell 终端。

### 使用 pnpm（推荐）

```powershell
cd D:\CoWorkProjects\WanLvSystem\wanlv-web
pnpm install
pnpm dev
```

### 没有 pnpm 时使用 npm

```powershell
cd D:\CoWorkProjects\WanLvSystem\wanlv-web
npm install
npm run dev
```

前端默认地址：<http://127.0.0.1:5173>

启动前请检查 `wanlv-web/.env` 和 `.env.local` 中的业务后端、Agent、数字人和
地图服务地址。生产构建方式见 [`wanlv-web/README.md`](wanlv-web/README.md)。

## 四、启动数字人

数字人是可选服务。进入目录后选择男或女数字人脚本：

### 男数字人

```powershell
cd D:\CoWorkProjects\WanLvSystem\Wanlv-livetalking
.\start-male.bat
```

- 服务端口：8010
- 测试页：<http://127.0.0.1:8010/webrtcapi.html>
- Dashboard：<http://127.0.0.1:8010/dashboard.html>

### 女数字人

```powershell
cd D:\CoWorkProjects\WanLvSystem\Wanlv-livetalking
.\start-famale.bat
```

- 服务端口：8011
- 测试页：<http://127.0.0.1:8011/webrtcapi.html>
- Dashboard：<http://127.0.0.1:8011/dashboard.html>

两个脚本使用不同端口，可以同时启动，但模型加载会占用较多显存和内存。

## 日常启动速查

依次在不同终端中运行：

```powershell
cd D:\CoWorkProjects\WanLvSystem\python-back
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8081 --reload
```

```powershell
cd D:\CoWorkProjects\WanLvSystem\wanlv-agent
.\.venv\Scripts\python.exe api_server.py
```

```powershell
cd D:\CoWorkProjects\WanLvSystem\wanlv-web
pnpm dev
```

数字人按需执行 `start-male.bat` 或 `start-famale.bat`。

## 服务端口汇总

| 服务 | 地址 |
| --- | --- |
| MySQL | `127.0.0.1:3306` |
| Agent | `http://127.0.0.1:8000` |
| 男数字人 | `http://127.0.0.1:8010` |
| 女数字人 | `http://127.0.0.1:8011` |
| Python 业务后端 | `http://127.0.0.1:8081` |
| Web 前端 | `http://127.0.0.1:5173` |

## 常见问题

### 没有激活虚拟环境也能启动吗？

可以。使用 `.\.venv\Scripts\python.exe` 会直接调用项目自己的虚拟环境，不要求
先执行 `Activate.ps1`。不要直接使用系统 Python 启动，以免误用全局依赖。

### 修改 requirements.txt 后怎么办？

分别进入发生变化的 Python 项目并重新同步：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Ctrl+C 后出现 CancelledError 或 KeyboardInterrupt

如果错误发生在主动按下 `Ctrl+C`、Uvicorn reload 或 WatchFiles 重载期间，通常
只是异步任务被取消时打印的退出堆栈，不代表业务启动失败。重新启动服务即可。

### Agent 第一次启动很慢

本地 Embedding 模型首次使用时可能需要下载并加载权重，Chroma collection 为空
时还会自动训练知识库。后续启动会复用本地模型缓存和持久化向量数据。

### 如何确认 Agent 使用了 Chroma？

访问 `/knowledge/status` 检查 collection count，并在 Agent 日志中搜索
`[RAG retrieval]`。日志中应显示召回数量、来源和文本预览。

### 是否还需要启动 Java 后端？

不需要。`wanlv-back` 已归档，不再启动原来的 8080 服务。该目录目前主要用于
保留历史实现、迁移资料和完整数据库建表 SQL。

## 停止服务

在各服务终端中按 `Ctrl+C`。批处理脚本启动的数字人服务也可以在对应窗口中按
`Ctrl+C` 停止。

简版命令仍可查看项目根目录的 [`运行指令.txt`](运行指令.txt)。
