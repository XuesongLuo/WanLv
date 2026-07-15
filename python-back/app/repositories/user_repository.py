from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_admin_by_username(self, username: str) -> dict[str, Any] | None:
        return self._fetch_one(
            """
            select * from sys_admin_user
            where username = :username
            limit 1
            """,
            {"username": username},
        )

    def get_admin_by_id(self, user_id: int) -> dict[str, Any] | None:
        return self._fetch_one(
            """
            select * from sys_admin_user
            where id = :user_id
            limit 1
            """,
            {"user_id": user_id},
        )

    def insert_admin(self, payload: dict[str, Any]) -> int:
        sql = text(
            """
            insert into sys_admin_user (
                username, password, real_name, phone, email, avatar_url, role,
                scenic_spot, status, last_login_time, remark, deleted, create_time, update_time
            ) values (
                :username, :password, :real_name, :phone, :email, :avatar_url, :role,
                :scenic_spot, :status, :last_login_time, :remark, :deleted, :create_time, :update_time
            )
            """
        )
        result = self.session.execute(sql, payload)
        self.session.commit()
        return int(result.lastrowid)

    def update_admin(self, user_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        sql = text(
            f"""
            update sys_admin_user
            set {", ".join(assignments)}
            where id = :id and deleted = 0
            """
        )
        params = dict(updates)
        params["id"] = user_id
        self.session.execute(sql, params)
        self.session.commit()

    def logical_delete_admin(self, user_id: int) -> None:
        self.session.execute(
            text(
                """
                update sys_admin_user
                set deleted = 1, status = 0, update_time = now()
                where id = :user_id and deleted = 0
                """
            ),
            {"user_id": user_id},
        )
        self.session.commit()

    def list_admins(self, offset: int, limit: int) -> tuple[int, list[dict[str, Any]]]:
        return self._paginate(
            "sys_admin_user",
            offset=offset,
            limit=limit,
        )

    def get_normal_user_by_username(self, username: str) -> dict[str, Any] | None:
        return self._fetch_one(
            """
            select * from sys_normal_user
            where username = :username
            limit 1
            """,
            {"username": username},
        )

    def get_normal_user_by_phone(self, phone: str) -> dict[str, Any] | None:
        return self._fetch_one(
            """
            select * from sys_normal_user
            where phone = :phone and deleted = 0
            limit 1
            """,
            {"phone": phone},
        )

    def get_normal_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        return self._fetch_one(
            """
            select * from sys_normal_user
            where id = :user_id
            limit 1
            """,
            {"user_id": user_id},
        )

    def get_normal_user_by_id_card_hash(self, id_card_hash: str) -> dict[str, Any] | None:
        return self._fetch_one(
            """
            select * from sys_normal_user
            where id_card_hash = :id_card_hash
              and real_name_status = 1
              and deleted = 0
            limit 1
            """,
            {"id_card_hash": id_card_hash},
        )

    def insert_normal_user(self, payload: dict[str, Any]) -> int:
        sql = text(
            """
            insert into sys_normal_user (
                username, password, nickname, phone, email, avatar_url, gender, age,
                interest_tags, status, real_name_status, real_name, id_card_masked,
                id_card_hash, real_name_time, last_login_time, deleted, create_time, update_time
            ) values (
                :username, :password, :nickname, :phone, :email, :avatar_url, :gender, :age,
                :interest_tags, :status, :real_name_status, :real_name, :id_card_masked,
                :id_card_hash, :real_name_time, :last_login_time, :deleted, :create_time, :update_time
            )
            """
        )
        result = self.session.execute(sql, payload)
        self.session.commit()
        return int(result.lastrowid)

    def update_normal_user(self, user_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        sql = text(
            f"""
            update sys_normal_user
            set {", ".join(assignments)}
            where id = :id and deleted = 0
            """
        )
        params = dict(updates)
        params["id"] = user_id
        self.session.execute(sql, params)
        self.session.commit()

    def update_normal_user_real_name(self, user_id: int, updates: dict[str, Any]) -> None:
        self.update_normal_user(user_id, updates)

    def logical_delete_normal_user(self, user_id: int) -> None:
        self.session.execute(
            text(
                """
                update sys_normal_user
                set deleted = 1, status = 0, update_time = now()
                where id = :user_id and deleted = 0
                """
            ),
            {"user_id": user_id},
        )
        self.session.commit()

    def list_normal_users(self, offset: int, limit: int) -> tuple[int, list[dict[str, Any]]]:
        return self._paginate(
            "sys_normal_user",
            offset=offset,
            limit=limit,
        )

    def update_admin_login_time(self, user_id: int, last_login_time: datetime) -> None:
        self._update_login_time("sys_admin_user", user_id, last_login_time)

    def update_normal_login_time(self, user_id: int, last_login_time: datetime) -> None:
        self._update_login_time("sys_normal_user", user_id, last_login_time)

    def _update_login_time(self, table_name: str, user_id: int, last_login_time: datetime) -> None:
        self.session.execute(
            text(
                f"""
                update {table_name}
                set last_login_time = :last_login_time, update_time = now()
                where id = :user_id
                """
            ),
            {"user_id": user_id, "last_login_time": last_login_time},
        )
        self.session.commit()

    def _paginate(self, table_name: str, *, offset: int, limit: int) -> tuple[int, list[dict[str, Any]]]:
        total = self.session.execute(
            text(f"select count(*) from {table_name} where deleted = 0")
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select * from {table_name}
                where deleted = 0
                order by create_time desc, id desc
                limit :limit offset :offset
                """
            ),
            {"limit": limit, "offset": offset},
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def _fetch_one(self, sql: str, params: dict[str, Any]) -> dict[str, Any] | None:
        row = self.session.execute(text(sql), params).mappings().first()
        return dict(row) if row else None

