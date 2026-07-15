from fastapi import APIRouter

from agent_service.api.runtime import ensure_feature_enabled
from rag.knowledge_sources import get_active_knowledge_source_name
from utils.config_handler import get_active_embedding_provider
from utils.logger_handler import logger
from utils.vector_bootstrap import get_active_vector_collection_state

router = APIRouter()


@router.get("/knowledge/status")
async def get_knowledge_status():
    ensure_feature_enabled("knowledge-train")
    state = get_active_vector_collection_state()
    return {
        "code": 200,
        "message": "知识库状态查询成功。",
        "data": {
            "embeddingProvider": get_active_embedding_provider(),
            "knowledgeSource": get_active_knowledge_source_name(),
            "collection": state.collection_name,
            "count": state.count,
            "ready": state.count > 0,
        },
    }


@router.post("/knowledge/train")
async def train_knowledge_documents():
    ensure_feature_enabled("knowledge-train")
    try:
        from agent_service.repositories.vector import get_vector_store_service

        vs = get_vector_store_service()
        vs.load_document()
        return {"code": 200, "message": "知识库训练完成。"}
    except Exception as exc:
        logger.exception("知识库训练失败")
        return {"code": 500, "message": f"知识库训练失败: {exc}"}
