from __future__ import annotations

import argparse
import re
from pathlib import Path

from app.core.config import settings
from app.db.bootstrap import _connect, init_database_and_legacy_schema
from app.db.schema import init_business_schema


CURATED_SEED_TABLES = {
    "scenic_area",
    "scenic_spot",
    "scenic_geo_feature",
    "tour_route",
    "tour_route_geo",
    "tour_route_spot",
    "spot_reservation_rule",
}
DEFAULT_SEED_PATH = Path(__file__).resolve().parent / "seeds" / "wanlv_curated_data.sql"
_INSERT_TABLE_PATTERN = re.compile(r"(?is)^\s*INSERT\s+INTO\s+`?([A-Za-z0-9_]+)`?")


def import_curated_seed_data(seed_path: Path = DEFAULT_SEED_PATH) -> tuple[int, int]:
    init_database_and_legacy_schema(force=True)
    init_business_schema(force=True)

    resolved_path = seed_path.expanduser().resolve()
    if not resolved_path.is_file():
        raise FileNotFoundError(f"Curated seed SQL was not found: {resolved_path}")

    statements = split_sql_statements(resolved_path.read_text(encoding="utf-8-sig"))
    inserts = [_normalize_seed_insert(statement) for statement in statements]
    inserts = [statement for statement in inserts if statement]
    if not inserts:
        raise RuntimeError(f"No seed INSERT statements found: {resolved_path}")

    inserted = 0
    connection = _connect(database=settings.mysql_db, autocommit=False)
    try:
        with connection.cursor() as cursor:
            for statement in inserts:
                inserted += max(cursor.execute(statement), 0)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return inserted, len(inserts) - inserted


def split_sql_statements(sql_text: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    quote: str | None = None
    escaped = False
    line_comment = False
    block_comment = False
    index = 0

    while index < len(sql_text):
        char = sql_text[index]
        next_char = sql_text[index + 1] if index + 1 < len(sql_text) else ""

        if line_comment:
            if char in "\r\n":
                line_comment = False
                current.append(char)
            index += 1
            continue
        if block_comment:
            if char == "*" and next_char == "/":
                block_comment = False
                index += 2
            else:
                index += 1
            continue
        if quote:
            current.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                if next_char == quote:
                    current.append(next_char)
                    index += 1
                else:
                    quote = None
            index += 1
            continue

        if char in ("'", '"', "`"):
            quote = char
            current.append(char)
            index += 1
            continue
        if char == "#":
            line_comment = True
            index += 1
            continue
        if char == "-" and next_char == "-":
            line_comment = True
            index += 2
            continue
        if char == "/" and next_char == "*":
            block_comment = True
            index += 2
            continue
        if char == ";":
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
            index += 1
            continue

        current.append(char)
        index += 1

    trailing = "".join(current).strip()
    if trailing:
        statements.append(trailing)
    return statements


def _normalize_seed_insert(statement: str) -> str | None:
    match = _INSERT_TABLE_PATTERN.match(statement)
    if not match:
        if statement.strip():
            raise ValueError("Curated seed file may contain only INSERT INTO statements")
        return None
    table_name = match.group(1)
    if table_name not in CURATED_SEED_TABLES:
        raise ValueError(f"Seed import is not allowed for table: {table_name}")
    return re.sub(r"(?is)^\s*INSERT\s+INTO", "INSERT IGNORE INTO", statement, count=1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the WanLv schema and explicitly import curated reusable business data."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_SEED_PATH,
        help="Path to the curated INSERT-only SQL file.",
    )
    args = parser.parse_args()
    inserted, skipped = import_curated_seed_data(args.file)
    print(
        f"Curated data import completed: database={settings.mysql_db} "
        f"inserted={inserted} skipped_existing={skipped}"
    )


if __name__ == "__main__":
    main()
