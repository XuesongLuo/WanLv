from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class ProfileRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_user_id(self, user_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from user_digital_profile
                where user_id = :user_id
                limit 1
                """
            ),
            {"user_id": user_id},
        ).mappings().first()
        return dict(row) if row else None

    def list_profiles(self, *, offset: int, limit: int) -> tuple[int, list[dict[str, Any]]]:
        total = self.session.execute(text("select count(*) from user_digital_profile")).scalar_one()
        rows = self.session.execute(
            text(
                """
                select *
                from user_digital_profile
                order by update_time desc, id desc
                limit :limit offset :offset
                """
            ),
            {"limit": limit, "offset": offset},
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

