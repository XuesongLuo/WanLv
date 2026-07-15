from __future__ import annotations

from dataclasses import dataclass

import chromadb

from utils.logger_handler import logger
from utils.path_tool import get_abs_path
from utils.vector_profile import build_vector_profile


@dataclass(frozen=True)
class ActiveVectorCollectionState:
    persist_directory: str
    collection_name: str
    count: int


def get_active_vector_collection_state() -> ActiveVectorCollectionState:
    profile = build_vector_profile()
    persist_directory = get_abs_path(str(profile["persist_directory"]))
    collection_name = str(profile["collection_name"])
    client = chromadb.PersistentClient(path=persist_directory)
    collections = {collection.name: collection for collection in client.list_collections()}
    collection = collections.get(collection_name)
    count = 0 if collection is None else collection.count()
    return ActiveVectorCollectionState(
        persist_directory=persist_directory,
        collection_name=collection_name,
        count=count,
    )


def train_active_vector_collection_if_empty() -> ActiveVectorCollectionState:
    try:
        state = get_active_vector_collection_state()
    except Exception:
        logger.exception("[vector bootstrap] failed to inspect active Chroma collection")
        raise

    if state.count > 0:
        logger.info(
            "[vector bootstrap] active collection is ready: path=%s collection=%s count=%s",
            state.persist_directory,
            state.collection_name,
            state.count,
        )
        _preload_vector_store()
        return state

    logger.info(
        "[vector bootstrap] active collection is empty; starting knowledge training: "
        "path=%s collection=%s",
        state.persist_directory,
        state.collection_name,
    )

    vector_store = _preload_vector_store()
    vector_store.load_document()
    trained_state = get_active_vector_collection_state()
    if trained_state.count > 0:
        logger.info(
            "[vector bootstrap] knowledge training completed: collection=%s count=%s",
            trained_state.collection_name,
            trained_state.count,
        )
    else:
        logger.warning(
            "[vector bootstrap] active collection is still empty after training; "
            "check the configured knowledge source and python-back availability: "
            "collection=%s",
            trained_state.collection_name,
        )
    return trained_state


def _preload_vector_store():
    logger.info("[vector bootstrap] preloading embedding model and Chroma retriever")
    from rag.vector_store import get_vector_store_service

    vector_store = get_vector_store_service()
    vector_store.get_retriever()
    logger.info("[vector bootstrap] embedding model and Chroma retriever are ready")
    return vector_store
