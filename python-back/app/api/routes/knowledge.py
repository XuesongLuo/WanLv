from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, require_super_admin
from app.core.response import success_response
from app.db.session import get_db
from app.domain.knowledge.schemas import KnowledgeDocumentSaveRequest
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge")


@router.get("/documents")
async def list_knowledge_documents(db: Session = Depends(get_db)):
    return success_response(KnowledgeService(db).list_documents().model_dump())


@router.post("/documents")
async def save_knowledge_document(
    payload: KnowledgeDocumentSaveRequest,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    result = KnowledgeService(db).save_document(filename=payload.filename, content=payload.content)
    return success_response(result.model_dump(), msg="知识文档已保存")


@router.delete("/documents/{filename}")
async def delete_knowledge_document(
    filename: str,
    _: CurrentUser = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    result = KnowledgeService(db).delete_document(filename)
    return success_response(result.model_dump(), msg="知识文档已删除")


@router.post("/train")
async def train_knowledge_documents(
    _: CurrentUser = Depends(require_super_admin),
):
    result = KnowledgeService().trigger_agent_train()
    return success_response(result.model_dump(), msg="知识训练已触发")
