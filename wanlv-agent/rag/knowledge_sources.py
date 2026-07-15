from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Protocol

from langchain_core.documents import Document

from utils.config_handler import chroma_conf
from utils.file_handler import get_file_md5_hex, listdir_with_allowed_type, pdf_loader, text_loader
from utils.http_request_tool import HttpRequestError, request_json
from utils.logger_handler import logger
from utils.path_tool import get_abs_path


@dataclass(frozen=True)
class KnowledgeSourceDocument:
    source_id: str
    content_hash: str
    documents: list[Document]


class KnowledgeSourceProvider(Protocol):
    provider_name: str

    def iter_documents(self) -> list[KnowledgeSourceDocument]: ...


class LocalDirectoryKnowledgeSource:
    provider_name = "local_directory"

    def __init__(self) -> None:
        self.data_path = get_abs_path(chroma_conf["data_path"])
        self.allowed_types = tuple(chroma_conf["allow_knowledge_file_type"])

    def iter_documents(self) -> list[KnowledgeSourceDocument]:
        source_documents: list[KnowledgeSourceDocument] = []
        for file_path in listdir_with_allowed_type(self.data_path, self.allowed_types):
            content_hash = get_file_md5_hex(file_path)
            if not content_hash:
                continue
            documents = self._load_file(file_path)
            if not documents:
                continue
            for document in documents:
                document.metadata.setdefault("knowledge_source_provider", self.provider_name)
            source_documents.append(
                KnowledgeSourceDocument(
                    source_id=file_path,
                    content_hash=content_hash,
                    documents=documents,
                )
            )
        return source_documents

    def _load_file(self, file_path: str) -> list[Document]:
        if file_path.endswith("txt"):
            return text_loader(file_path)
        if file_path.endswith("pdf"):
            return pdf_loader(file_path)
        return []


class BackendKnowledgeSource:
    provider_name = "backend"

    def __init__(self) -> None:
        source_conf = chroma_conf.get("knowledge_source", {})
        self.base_url = source_conf.get("backend_base_url", "http://127.0.0.1:8081")
        self.path = source_conf.get("backend_path", "/api/v1/knowledge/documents")
        self.timeout = source_conf.get("timeout", 30)

    def iter_documents(self) -> list[KnowledgeSourceDocument]:
        try:
            response = request_json(
                method="GET",
                base_url=self.base_url,
                path=self.path,
                timeout=self.timeout,
            )
        except HttpRequestError as exc:
            logger.error("[knowledge source] backend provider failed: %s", exc)
            return self._fallback_documents()

        payload = response.get("data") or {}
        documents = payload.get("documents") or []
        source_documents: list[KnowledgeSourceDocument] = []
        for item in documents:
            content = str(item.get("content") or "")
            if not content.strip():
                continue
            metadata = item.get("metadata") or {}
            metadata["knowledge_source_provider"] = self.provider_name
            metadata["source_id"] = str(item.get("sourceId") or "")
            source_id = str(item.get("sourceId") or item.get("filename") or self._hash_content(content))
            content_hash = str(item.get("contentHash") or self._hash_content(content))
            source_documents.append(
                KnowledgeSourceDocument(
                    source_id=source_id,
                    content_hash=content_hash,
                    documents=[Document(page_content=content, metadata=metadata)],
                )
            )
        return source_documents

    def _hash_content(self, content: str) -> str:
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def _fallback_documents(self) -> list[KnowledgeSourceDocument]:
        source_conf = chroma_conf.get("knowledge_source", {})
        if source_conf.get("fallback_provider") != "local_directory":
            return []
        logger.warning("[knowledge source] fallback to local_directory")
        return LocalDirectoryKnowledgeSource().iter_documents()


def get_knowledge_source_provider() -> KnowledgeSourceProvider:
    provider_name = (chroma_conf.get("knowledge_source", {}) or {}).get("provider", "local_directory")
    if provider_name == "backend":
        return BackendKnowledgeSource()
    return LocalDirectoryKnowledgeSource()


def get_active_knowledge_source_name() -> str:
    return get_knowledge_source_provider().provider_name
