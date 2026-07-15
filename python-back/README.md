# Python Back

`python-back` is the primary business backend for WanLvSystem.

主要能力包括：

- FastAPI app entry
- centralized settings
- unified API response shape
- exception handling
- MySQL 数据库和业务表自动初始化
- health/readiness endpoints
- domain-oriented package layout for later migration

## Windows PowerShell 运行方式

以下命令都需要在 `python-back/` 目录中执行。

### 首次运行（还没有虚拟环境）

创建项目独立的 `.venv` 虚拟环境并安装依赖：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

如果还没有 `.env`，从示例配置创建一份，然后按本机数据库和服务配置修改：

```powershell
Copy-Item .env.example .env
```

启动服务：

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8081 --reload
```

启动前只需要保证 MySQL 服务已经运行，并且 `.env` 中的 MySQL 账号具有
`CREATE DATABASE`、`CREATE TABLE` 和 `ALTER TABLE` 权限。首次启动会自动：

1. 创建 `.env` 中 `MYSQL_DB` 指定的数据库（默认 `wanlv`）。
2. 从原 Java 系统 SQL 创建 19 张完整业务表。
3. 创建 `session_analysis_report` 和 `knowledge_content_document` 两张 Python 新表。

初始化是幂等的，后续每次启动都会检查并补齐结构，不会执行旧 SQL 中的
`DROP TABLE`、`INSERT` 或历史 `ALTER TABLE`，因此不会删除或覆盖已有业务数据。

### 新电脑首次导入精选业务数据（可选）

如果希望新数据库同时带有可直接使用的景区基础数据，在启动服务前额外执行：

```powershell
python -m app.db.seed_import
```

如果没有激活虚拟环境：

```powershell
.\.venv\Scripts\python.exe -m app.db.seed_import
```

该命令本身会先自动创建数据库和全部 21 张表，再导入仓库内置的精简数据，
因此不要求 Uvicorn 已经启动。导入完成后再执行正常启动命令即可。这个命令仅在
新环境需要基础数据时执行，日常启动不需要执行。

精简数据来自 `2026-06-02` 的 `wanlv.sql` 备份，共 50 条：

- 保留：东湖植物园、灵山胜境、所属景点、地图道路、官方路线、路线轨迹、
  路线景点关系，以及灵山胜境的有效预约规则。
- 排除：所有建表/删表语句、测试景区、账号密码和手机号、聊天消息、会话画像、
  点击日志、预约订单、游客信息、个人生成路线以及已经过期的预约时段。

导入使用 `INSERT IGNORE` 并在一个事务中执行。重复运行会跳过已存在的记录，
不会覆盖已修改的数据。精简文件位于
`app/db/seeds/wanlv_curated_data.sql`。完整筛选依据见
`docs/sql-seed-curation.md`。

启动成功后可以访问：

- API 文档：`http://127.0.0.1:8081/docs`
- 健康检查：`http://127.0.0.1:8081/api/v1/health`

### 已有虚拟环境（日常启动）

激活虚拟环境后启动：

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8081 --reload
```

也可以不激活虚拟环境，直接使用其中的 Python：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8081 --reload
```

按 `Ctrl+C` 停止服务。

## 数据库自动初始化配置

默认配置如下：

```dotenv
MYSQL_DB=wanlv
WANLV_SCHEMA_AUTO_INIT=true
WANLV_LEGACY_SCHEMA_PATH=../wanlv-back/src/main/resources/sql/wanlv.sql
```

`WANLV_LEGACY_SCHEMA_PATH` 可以使用绝对路径，也可以使用相对于 `python-back/`
的路径。默认值指向仓库中保留的原 Java 完整建表 SQL，因此把整个
`WanLvSystem` 项目复制到新电脑后无需修改该路径。如果单独部署 `python-back`，
需要同时携带该 SQL 文件，并将此变量改为它的新位置。

如需由 DBA 单独管理数据库结构，可以设置 `WANLV_SCHEMA_AUTO_INIT=false`；此时
服务启动不会自动建库或建表。注意，显式执行 `python -m app.db.seed_import` 时
仍会为导入主动创建所需结构。

## Migration documents

- `docs/python-back-agent-separation-blueprint.md`
- `docs/current-module-migration-inventory.md`
