from __future__ import annotations

from pathlib import Path

import pymysql

from utils.config_handler import load_mysql_config
from utils.logger_handler import logger
from utils.path_tool import get_abs_path


def _split_sql_statements(sql_text: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []

    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            statement = "\n".join(current).strip()
            if statement:
                statements.append(statement[:-1].strip())
            current = []

    if current:
        statement = "\n".join(current).strip()
        if statement:
            statements.append(statement)

    return statements


def init_agent_schema() -> None:
    mysql_config = load_mysql_config()
    if not mysql_config.get("mysql_auto_init_agent_schema", True):
        logger.info("[db initializer] agent schema auto init disabled")
        return

    agent_database = mysql_config.get("mysql_agent_database") or "wanlv_agent"
    schema_path = Path(get_abs_path("db/agent_chat_schema.sql"))
    sql_text = schema_path.read_text(encoding="utf-8")
    statements = _split_sql_statements(sql_text)

    connection = pymysql.connect(
        host=mysql_config["mysql_host"],
        port=int(mysql_config["mysql_port"]),
        user=mysql_config["mysql_user"],
        password=mysql_config["mysql_password"],
        charset="utf8mb4",
        autocommit=True,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{agent_database}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            )
            cursor.execute(f"USE `{agent_database}`")

            for statement in statements:
                cursor.execute(statement)

            _ensure_agent_schema_columns(cursor)

        logger.info("[db initializer] agent schema initialized successfully, database=%s", agent_database)
    finally:
        connection.close()


def _ensure_agent_schema_columns(cursor) -> None:
    """Backfill columns required by newer agent-service versions."""
    _add_column_if_missing(
        cursor,
        "agent_langchain_message",
        "create_time",
        "`create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'",
    )

    session_columns = {
        "tenant_id": "`tenant_id` varchar(64) DEFAULT NULL COMMENT '租户ID，支持多项目隔离'",
        "app_code": "`app_code` varchar(64) DEFAULT NULL COMMENT '应用编码，用于区分接入项目'",
        "assistant_code": "`assistant_code` varchar(64) DEFAULT NULL COMMENT '助手编码，用于区分不同agent实例'",
        "channel": "`channel` varchar(32) DEFAULT NULL COMMENT '会话渠道，如APP/WEB/WECHAT/VOICE'",
        "end_user_id": "`end_user_id` varchar(100) DEFAULT NULL COMMENT '终端用户标识，兼容非数值型用户ID'",
        "user_name": "`user_name` varchar(100) DEFAULT NULL COMMENT '用户账号或名称'",
        "user_nickname": "`user_nickname` varchar(100) DEFAULT NULL COMMENT '用户昵称'",
        "age": "`age` int DEFAULT NULL COMMENT '用户年龄'",
        "gender": "`gender` varchar(20) DEFAULT NULL COMMENT '用户性别'",
        "report_date": "`report_date` date DEFAULT NULL COMMENT '会话归属日期'",
        "context_json": "`context_json` json DEFAULT NULL COMMENT '通用业务上下文，承载项目相关上下文信息'",
        "metadata_json": "`metadata_json` json DEFAULT NULL COMMENT '通用元数据，承载技术或链路附加信息'",
    }
    for column_name, column_ddl in session_columns.items():
        _add_column_if_missing(cursor, "agent_session", column_name, column_ddl)

    _modify_column_if_needed(
        cursor,
        "agent_session",
        "session_code",
        "varchar(191)",
        "`session_code` varchar(191) NOT NULL COMMENT '会话业务编码，供后端和客户端关联使用'",
    )
    _modify_column_if_needed(
        cursor,
        "agent_message",
        "session_code",
        "varchar(191)",
        "`session_code` varchar(191) NOT NULL COMMENT '会话业务编码，便于查询'",
    )
    _modify_column_if_needed(
        cursor,
        "agent_context_snapshot",
        "session_code",
        "varchar(191)",
        "`session_code` varchar(191) NOT NULL COMMENT '会话业务编码'",
    )
    _modify_column_if_needed(
        cursor,
        "agent_user_profile_snapshot",
        "session_code",
        "varchar(191)",
        "`session_code` varchar(191) NOT NULL COMMENT '会话业务编码'",
    )


def _add_column_if_missing(cursor, table_name: str, column_name: str, column_ddl: str) -> None:
    cursor.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE %s", (column_name,))
    if cursor.fetchone():
        return
    cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN {column_ddl}")


def _modify_column_if_needed(
    cursor,
    table_name: str,
    column_name: str,
    expected_type: str,
    column_ddl: str,
) -> None:
    cursor.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE %s", (column_name,))
    column = cursor.fetchone()
    if not column:
        return
    actual_type = str(column[1]).lower()
    if actual_type == expected_type.lower():
        return
    cursor.execute(f"ALTER TABLE `{table_name}` MODIFY COLUMN {column_ddl}")
