from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class KnowledgeRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_active_documents(self) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select id, filename, file_type, content, content_hash, source, create_time, update_time
                from knowledge_content_document
                where status = 1
                order by filename asc
                """
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    def get_document_by_filename(self, filename: str) -> dict[str, Any] | None:
        row = self.session.execute(
            text("select * from knowledge_content_document where filename = :filename limit 1"),
            {"filename": filename},
        ).mappings().first()
        return dict(row) if row else None

    def insert_if_absent(self, payload: dict[str, Any]) -> bool:
        result = self.session.execute(
            text(
                """
                insert ignore into knowledge_content_document (
                    filename, file_type, content, content_hash, status, source, create_time, update_time
                ) values (
                    :filename, :file_type, :content, :content_hash, 1, :source, now(), now()
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return bool(result.rowcount)

    def upsert_document(self, payload: dict[str, Any]) -> None:
        self.session.execute(
            text(
                """
                insert into knowledge_content_document (
                    filename, file_type, content, content_hash, status, source, create_time, update_time
                ) values (
                    :filename, :file_type, :content, :content_hash, 1, :source, now(), now()
                )
                on duplicate key update
                    file_type = values(file_type),
                    content = values(content),
                    content_hash = values(content_hash),
                    status = 1,
                    source = values(source),
                    update_time = now()
                """
            ),
            payload,
        )
        self.session.commit()

    def soft_delete_document(self, filename: str) -> bool:
        result = self.session.execute(
            text(
                """
                update knowledge_content_document
                set status = 0, update_time = now()
                where filename = :filename and status = 1
                """
            ),
            {"filename": filename},
        )
        self.session.commit()
        return bool(result.rowcount)
