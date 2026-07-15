from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings
from app.core.exceptions import AppException
from app.db.session import SessionLocal
from app.domain.knowledge.schemas import (
    KnowledgeDocumentListVO,
    KnowledgeDocumentMutationVO,
    KnowledgeDocumentVO,
    KnowledgeTrainResultVO,
)
from app.repositories.knowledge_repository import KnowledgeRepository

SAFE_FILENAME_PATTERN = re.compile(r"^[^/\\:*?\"<>|]+$")


class KnowledgeService:
    def __init__(self, session=None):
        self._owns_session = session is None
        self.session = session or SessionLocal()
        self.repository = KnowledgeRepository(self.session)

    def close(self) -> None:
        if self._owns_session:
            self.session.close()

    def list_documents(self) -> KnowledgeDocumentListVO:
        self._import_directory_documents()
        rows = self.repository.list_active_documents()
        documents = [self._build_document_vo(row) for row in rows]
        return KnowledgeDocumentListVO(source="python-back-database", documents=documents)

    def _import_directory_documents(self) -> None:
        knowledge_dir = self._knowledge_dir()
        allowed_types = self._allowed_types()
        if not knowledge_dir.exists() or not knowledge_dir.is_dir():
            return

        for path in sorted(knowledge_dir.iterdir(), key=lambda item: item.name.lower()):
            if not path.is_file():
                continue
            file_type = path.suffix.lower().lstrip(".")
            if file_type not in allowed_types:
                continue
            content = self._read_text(path)
            if not content.strip():
                continue
            content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()
            self.repository.insert_if_absent(
                {
                    "filename": path.name,
                    "file_type": file_type,
                    "content": content,
                    "content_hash": content_hash,
                    "source": "directory_migration",
                }
            )

    def _build_document_vo(self, row: dict) -> KnowledgeDocumentVO:
        return KnowledgeDocumentVO(
            sourceId=f"python-back:db:{row['id']}:{row['content_hash']}",
            filename=str(row["filename"]),
            fileType=str(row["file_type"]),
            content=str(row["content"]),
            contentHash=str(row["content_hash"]),
            metadata={
                "source": "python-back-database",
                "filename": str(row["filename"]),
                "file_type": str(row["file_type"]),
                "document_id": str(row["id"]),
            },
        )

    def save_document(self, *, filename: str, content: str) -> KnowledgeDocumentMutationVO:
        safe_filename = self._validate_filename(filename)
        file_type = self._validate_file_type(safe_filename)
        if not content.strip():
            raise AppException("知识文档内容不能为空")

        content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()
        self.repository.upsert_document(
            {
                "filename": safe_filename,
                "file_type": file_type,
                "content": content,
                "content_hash": content_hash,
                "source": "python-back",
            }
        )
        return KnowledgeDocumentMutationVO(
            filename=safe_filename,
            fileType=file_type,
            contentHash=content_hash,
        )

    def delete_document(self, filename: str) -> KnowledgeDocumentMutationVO:
        safe_filename = self._validate_filename(filename)
        file_type = self._validate_file_type(safe_filename)
        if not self.repository.soft_delete_document(safe_filename):
            raise AppException("知识文档不存在", code=404)
        return KnowledgeDocumentMutationVO(filename=safe_filename, fileType=file_type)

    def trigger_agent_train(self) -> KnowledgeTrainResultVO:
        url = f"{settings.wanlv_agent_base_url.rstrip('/')}/knowledge/train"
        timeout = max(settings.wanlv_agent_read_timeout_ms / 1000, 1)
        request = Request(url, data=b"", method="POST")
        try:
            with urlopen(request, timeout=timeout) as response:
                raw_body = response.read().decode("utf-8")
        except HTTPError as exc:
            raw_body = exc.read().decode("utf-8", errors="replace")
            raise AppException(f"Agent 知识训练触发失败: HTTP {exc.code}", details={"body": raw_body})
        except URLError as exc:
            raise AppException(f"调用 Agent 知识训练服务失败: {exc.reason}")
        except TimeoutError:
            raise AppException("Agent 知识训练服务响应超时，请稍后重试")

        agent_response = self._parse_agent_response(raw_body)
        agent_code = agent_response.get("code")
        if agent_code is not None and int(agent_code) != 200:
            raise AppException(
                str(agent_response.get("message") or "Agent 知识训练失败"),
                code=502,
                details={"agentResponse": agent_response},
            )
        return KnowledgeTrainResultVO(
            triggered=True,
            message=str(agent_response.get("message") or "知识训练已触发"),
            agentResponse=agent_response,
        )

    def _allowed_types(self) -> set[str]:
        return {
            item.strip().lower().lstrip(".")
            for item in settings.wanlv_knowledge_allowed_types.split(",")
            if item.strip()
        }

    def _read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def _knowledge_dir(self) -> Path:
        return Path(settings.wanlv_knowledge_dir)

    def _validate_filename(self, filename: str) -> str:
        safe_filename = (filename or "").strip()
        if not safe_filename:
            raise AppException("知识文档文件名不能为空")
        if not SAFE_FILENAME_PATTERN.match(safe_filename):
            raise AppException("知识文档文件名包含非法字符")
        return safe_filename

    def _validate_file_type(self, filename: str) -> str:
        file_type = Path(filename).suffix.lower().lstrip(".")
        if not file_type:
            raise AppException("知识文档文件名必须包含扩展名")
        if file_type not in self._allowed_types():
            raise AppException(f"不支持的知识文档类型：{file_type}")
        return file_type

    def _parse_agent_response(self, raw_body: str) -> dict:
        if not raw_body.strip():
            return {}
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise AppException("Agent 知识训练响应解析失败", details={"error": str(exc)})
        if not isinstance(parsed, dict):
            raise AppException("Agent 知识训练响应格式不正确")
        return parsed
