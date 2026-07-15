from __future__ import annotations

from pydantic import BaseModel, Field


class KnowledgeDocumentVO(BaseModel):
    sourceId: str
    filename: str
    fileType: str
    content: str
    contentHash: str
    metadata: dict[str, str] = Field(default_factory=dict)


class KnowledgeDocumentListVO(BaseModel):
    source: str = "python-back"
    documents: list[KnowledgeDocumentVO] = Field(default_factory=list)


class KnowledgeDocumentSaveRequest(BaseModel):
    filename: str
    content: str


class KnowledgeDocumentMutationVO(BaseModel):
    filename: str
    fileType: str
    contentHash: str | None = None


class KnowledgeTrainResultVO(BaseModel):
    triggered: bool
    message: str
    agentResponse: dict | None = None
