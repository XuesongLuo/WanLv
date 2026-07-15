from __future__ import annotations

import logging
import re
from pathlib import Path

import pymysql

from app.core.config import settings


logger = logging.getLogger("uvicorn.error")
_VALID_DATABASE_NAME = re.compile(r"^[A-Za-z0-9_]+$")


def init_database_and_legacy_schema(*, force: bool = False) -> None:
    if not settings.wanlv_schema_auto_init and not force:
        logger.info("[database bootstrap] automatic schema initialization is disabled")
        return

    database_name = settings.mysql_db.strip()
    if not _VALID_DATABASE_NAME.fullmatch(database_name):
        raise ValueError(f"Invalid MYSQL_DB value: {database_name!r}")

    _create_database(database_name)
    statements = _load_legacy_create_statements()
    legacy_table_count = sum(
        statement.lstrip().upper().startswith("CREATE TABLE") for statement in statements
    )

    connection = _connect(database=database_name)
    try:
        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
            _ensure_agent_audit_columns(cursor, database_name)
        logger.info(
            "[database bootstrap] database and legacy schema are ready: database=%s tables=%s",
            database_name,
            legacy_table_count,
        )
    finally:
        connection.close()


def _create_database(database_name: str) -> None:
    connection = _connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database_name}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            )
    finally:
        connection.close()


def _connect(*, database: str | None = None, autocommit: bool = True):
    connection_args = {
        "host": settings.mysql_host,
        "port": int(settings.mysql_port),
        "user": settings.mysql_user,
        "password": settings.mysql_password,
        "charset": "utf8mb4",
        "autocommit": autocommit,
    }
    if database:
        connection_args["database"] = database
    return pymysql.connect(**connection_args)


def _load_legacy_create_statements() -> list[str]:
    schema_path = _resolve_legacy_schema_path()
    if not schema_path.is_file():
        raise FileNotFoundError(
            "Legacy business schema SQL was not found. "
            f"Set WANLV_LEGACY_SCHEMA_PATH or restore the repository file: {schema_path}"
        )

    sql_text = schema_path.read_text(encoding="utf-8-sig")
    sql_text = re.sub(r"/\*.*?\*/", "", sql_text, flags=re.DOTALL)
    statements: list[str] = []
    current: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            normalized = _normalize_schema_statement("\n".join(current).strip())
            if normalized:
                statements.append(normalized)
            current = []

    if current:
        normalized = _normalize_schema_statement("\n".join(current).strip())
        if normalized:
            statements.append(normalized)

    create_statements = [item for item in statements if item.lstrip().upper().startswith("CREATE TABLE")]
    if not create_statements:
        raise RuntimeError(f"No CREATE TABLE statements found in legacy schema: {schema_path}")
    return statements


def _resolve_legacy_schema_path() -> Path:
    python_back_root = Path(__file__).resolve().parents[2]
    configured_path = Path(settings.wanlv_legacy_schema_path).expanduser()
    if not configured_path.is_absolute():
        configured_path = python_back_root / configured_path
    return configured_path.resolve()


def _normalize_schema_statement(statement: str) -> str | None:
    trimmed = statement.strip().rstrip(";").strip()
    upper = trimmed.upper()
    if upper.startswith("SET "):
        return trimmed
    if upper.startswith(("DROP TABLE", "INSERT INTO", "ALTER TABLE")):
        return None
    if upper.startswith("CREATE TABLE "):
        return re.sub(
            r"(?i)^CREATE\s+TABLE\s+(?!IF\s+NOT\s+EXISTS)",
            "CREATE TABLE IF NOT EXISTS ",
            trimmed,
            count=1,
        )
    return None


def _ensure_agent_audit_columns(cursor, database_name: str) -> None:
    columns = [
        ("spot_reservation_order", "tenant_id", "`tenant_id` varchar(64) NULL DEFAULT NULL COMMENT 'Agent租户ID' AFTER `agent_session_code`"),
        ("spot_reservation_order", "app_code", "`app_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent应用编码' AFTER `tenant_id`"),
        ("spot_reservation_order", "assistant_code", "`assistant_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent助手编码' AFTER `app_code`"),
        ("spot_reservation_order", "channel", "`channel` varchar(64) NULL DEFAULT NULL COMMENT 'Agent渠道编码' AFTER `assistant_code`"),
        ("spot_reservation_order", "end_user_id", "`end_user_id` varchar(128) NULL DEFAULT NULL COMMENT 'Agent外部用户标识' AFTER `channel`"),
        ("spot_reservation_order", "request_context_json", "`request_context_json` text NULL COMMENT 'Agent请求上下文JSON' AFTER `end_user_id`"),
        ("agent_route_geo", "agent_session_code", "`agent_session_code` varchar(191) NULL DEFAULT NULL COMMENT 'Agent会话编号' AFTER `route_name`"),
        ("agent_route_geo", "tenant_id", "`tenant_id` varchar(64) NULL DEFAULT NULL COMMENT 'Agent租户ID' AFTER `agent_session_code`"),
        ("agent_route_geo", "app_code", "`app_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent应用编码' AFTER `tenant_id`"),
        ("agent_route_geo", "assistant_code", "`assistant_code` varchar(64) NULL DEFAULT NULL COMMENT 'Agent助手编码' AFTER `app_code`"),
        ("agent_route_geo", "channel", "`channel` varchar(64) NULL DEFAULT NULL COMMENT 'Agent渠道编码' AFTER `assistant_code`"),
        ("agent_route_geo", "end_user_id", "`end_user_id` varchar(128) NULL DEFAULT NULL COMMENT 'Agent外部用户标识' AFTER `channel`"),
        ("agent_route_geo", "request_context_json", "`request_context_json` text NULL COMMENT 'Agent请求上下文JSON' AFTER `end_user_id`"),
    ]
    for table_name, column_name, column_ddl in columns:
        cursor.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_schema=%s AND table_name=%s AND column_name=%s LIMIT 1",
            (database_name, table_name, column_name),
        )
        if cursor.fetchone():
            continue
        cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN {column_ddl}")
