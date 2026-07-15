import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from agent_service.api.core_routes import router as core_router
from agent_service.api.knowledge_routes import router as knowledge_router
from utils.config_handler import get_agent_service_metadata
from utils.db_initializer import init_agent_schema
from utils.logger_handler import logger
from utils.vector_bootstrap import train_active_vector_collection_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    await asyncio.to_thread(init_agent_schema)
    try:
        await asyncio.to_thread(train_active_vector_collection_if_empty)
    except Exception:
        logger.exception("[vector bootstrap] automatic knowledge training failed; Agent will continue to start")
    yield


app = FastAPI(title="Agent Service API", version="1.0", lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(core_router)

supported_features = set(get_agent_service_metadata().get("supported_features") or [])
if "knowledge-train" in supported_features:
    app.include_router(knowledge_router)
if "knowledge-upload" in supported_features:
    from agent_service.api.knowledge_upload_routes import router as knowledge_upload_router

    app.include_router(knowledge_upload_router)
if {"session-analysis", "session-bind"} & supported_features:
    from agent_service.api.session_routes import router as session_router

    app.include_router(session_router)


if __name__ == "__main__":
    import uvicorn
    from utils.print_log import print_art_1229

    print_art_1229()
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
