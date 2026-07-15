from __future__ import annotations

import argparse
from pathlib import Path

import pymysql
import yaml


AGENT_CODE_COLUMNS = {
    "agent_session": ["session_code"],
    "agent_message": ["session_code"],
    "agent_context_snapshot": ["session_code"],
    "agent_user_profile_snapshot": ["session_code"],
    "agent_langchain_message": ["session_id"],
}
BUSINESS_CODE_COLUMNS = {"session_analysis_report": ["session_code"]}
BUSINESS_APP_TABLES = ["session_analysis_report", "spot_reservation_order", "agent_route_geo"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate the Agent app_code namespace atomically.")
    parser.add_argument("--old", default="wanlv-back")
    parser.add_argument("--new", default="wanlv-system")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((root / "wanlv-agent/config/mysql.yml").read_text(encoding="utf-8"))
    agent_db = config.get("mysql_agent_database") or config["mysql_database"]
    business_db = config["mysql_database"]
    connection = pymysql.connect(
        host=config["mysql_host"], port=int(config["mysql_port"]), user=config["mysql_user"],
        password=str(config["mysql_password"]), charset="utf8mb4", autocommit=False,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"select count(*) from `{agent_db}`.`agent_session` old "
                f"join `{agent_db}`.`agent_session` target "
                "on target.session_code=replace(old.session_code,%s,%s) and target.id<>old.id "
                "where old.session_code like %s",
                (f"app-{args.old}", f"app-{args.new}", f"%app-{args.old}%"),
            )
            collisions = int(cursor.fetchone()[0])
            if collisions:
                raise RuntimeError(f"Refusing migration: {collisions} target session_code collisions found")

            plan: list[tuple[str, str, int]] = []
            for table, columns in AGENT_CODE_COLUMNS.items():
                for column in columns:
                    plan.append((f"{agent_db}.{table}", column, _count_like(cursor, agent_db, table, column, f"%app-{args.old}%")))
            plan.append((f"{agent_db}.agent_session", "app_code", _count_equal(cursor, agent_db, "agent_session", "app_code", args.old)))
            for table, columns in BUSINESS_CODE_COLUMNS.items():
                for column in columns:
                    plan.append((f"{business_db}.{table}", column, _count_like(cursor, business_db, table, column, f"%app-{args.old}%")))
            for table in BUSINESS_APP_TABLES:
                plan.append((f"{business_db}.{table}", "app_code", _count_equal(cursor, business_db, table, "app_code", args.old)))
            print({"old": args.old, "new": args.new, "apply": args.apply, "plan": plan})
            if not args.apply:
                connection.rollback()
                return

            for table, columns in AGENT_CODE_COLUMNS.items():
                for column in columns:
                    _replace_scope(cursor, agent_db, table, column, args.old, args.new)
            cursor.execute(f"update `{agent_db}`.`agent_session` set app_code=%s where app_code=%s", (args.new, args.old))
            for table, columns in BUSINESS_CODE_COLUMNS.items():
                for column in columns:
                    _replace_scope(cursor, business_db, table, column, args.old, args.new)
            for table in BUSINESS_APP_TABLES:
                cursor.execute(f"update `{business_db}`.`{table}` set app_code=%s where app_code=%s", (args.new, args.old))
        connection.commit()
        print("migration committed")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _count_like(cursor, database: str, table: str, column: str, value: str) -> int:
    cursor.execute(f"select count(*) from `{database}`.`{table}` where cast(`{column}` as char) like %s", (value,))
    return int(cursor.fetchone()[0])


def _count_equal(cursor, database: str, table: str, column: str, value: str) -> int:
    cursor.execute(f"select count(*) from `{database}`.`{table}` where `{column}`=%s", (value,))
    return int(cursor.fetchone()[0])


def _replace_scope(cursor, database: str, table: str, column: str, old: str, new: str) -> None:
    cursor.execute(
        f"update `{database}`.`{table}` set `{column}`=replace(`{column}`,%s,%s) where cast(`{column}` as char) like %s",
        (f"app-{old}", f"app-{new}", f"%app-{old}%"),
    )


if __name__ == "__main__":
    main()
