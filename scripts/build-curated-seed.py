from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PYTHON_BACK_ROOT = PROJECT_ROOT / "python-back"
sys.path.insert(0, str(PYTHON_BACK_ROOT))

from app.db.seed_import import split_sql_statements  # noqa: E402


SELECTORS: dict[str, tuple[int, set[int]]] = {
    "scenic_area": (0, {3, 4}),
    "scenic_spot": (1, {3, 4}),
    "scenic_geo_feature": (1, {3, 4}),
    "tour_route": (1, {3, 4}),
    "tour_route_geo": (1, {7, 8}),
    "tour_route_spot": (1, {7, 8}),
    "spot_reservation_rule": (1, {4}),
}
INSERT_PATTERN = re.compile(r"(?is)^\s*INSERT\s+INTO\s+`([^`]+)`\s+VALUES\s*\((\d+)")
SECOND_INTEGER_PATTERN = re.compile(
    r"(?is)^\s*INSERT\s+INTO\s+`[^`]+`\s+VALUES\s*\(\d+\s*,\s*(\d+)"
)


def sanitize_statement(table_name: str, record_id: int, statement: str) -> str:
    if table_name == "scenic_area" and record_id == 3:
        return statement.replace("'111111111111'", "NULL", 1)
    if table_name == "scenic_area" and record_id == 4:
        sanitized = statement.replace("'苏州', '苏州市'", "'滨湖区', '无锡市滨湖区马山镇'", 1)
        sanitized = sanitized.replace("'08：00-20：00'", "'08:00-20:00'", 1)
        return sanitized.replace("'111111111111'", "NULL", 1)
    return statement


def curate(source_path: Path, output_path: Path) -> int:
    selected: list[str] = []
    for statement in split_sql_statements(source_path.read_text(encoding="utf-8-sig")):
        match = INSERT_PATTERN.match(statement)
        if not match:
            continue
        table_name = match.group(1)
        selector = SELECTORS.get(table_name)
        if not selector:
            continue
        field_index, allowed_ids = selector
        first_value = int(match.group(2))
        if field_index == 0:
            candidate_value = first_value
        else:
            second_match = SECOND_INTEGER_PATTERN.match(statement)
            if not second_match:
                continue
            candidate_value = int(second_match.group(1))
        if candidate_value in allowed_ids:
            selected.append(sanitize_statement(table_name, first_value, statement.strip()) + ";")

    header = """-- WanLv reusable business seed data.
-- Curated from the 2026-06-02 wanlv.sql backup.
-- Contains only real scenic-area master data and reusable configuration.
-- Excludes DDL, test scenic areas, accounts, personal data, messages, sessions,
-- interaction logs, historical routes, orders, visitors and expired slots.
-- Obvious placeholder contact data and the incorrect Ling Shan district/address
-- in the source backup were normalized during curation.

"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(header + "\n\n".join(selected) + "\n", encoding="utf-8")
    return len(selected)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the curated WanLv seed SQL file.")
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--output",
        type=Path,
        default=PYTHON_BACK_ROOT / "app" / "db" / "seeds" / "wanlv_curated_data.sql",
    )
    args = parser.parse_args()
    count = curate(args.source.resolve(), args.output.resolve())
    print(f"Curated seed generated: statements={count} output={args.output.resolve()}")


if __name__ == "__main__":
    main()
