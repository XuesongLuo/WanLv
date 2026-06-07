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
    """补齐历史版本 agent 表中可能缺失的字段。"""
    _add_column_if_missing(
        cursor,
        "agent_langchain_message",
        "create_time",
        "`create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'",
    )
    for column_name, column_ddl in {
        "user_name": "`user_name` varchar(100) DEFAULT NULL COMMENT '用户账号或名称'",
        "user_nickname": "`user_nickname` varchar(100) DEFAULT NULL COMMENT '用户昵称'",
        "age": "`age` int DEFAULT NULL COMMENT '用户年龄'",
        "gender": "`gender` varchar(20) DEFAULT NULL COMMENT '用户性别'",
        "report_date": "`report_date` date DEFAULT NULL COMMENT '会话归属日期'",
    }.items():
        _add_column_if_missing(cursor, "agent_session", column_name, column_ddl)


def _add_column_if_missing(cursor, table_name: str, column_name: str, column_ddl: str) -> None:
    cursor.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE %s", (column_name,))
    if cursor.fetchone():
        return
    cursor.execute(f"ALTER TABLE `{table_name}` ADD COLUMN {column_ddl}")
