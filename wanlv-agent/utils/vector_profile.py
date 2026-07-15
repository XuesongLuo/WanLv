import os
import re

from utils.config_handler import (
    chroma_conf,
    get_active_embedding_dimension,
    get_active_embedding_provider,
    rag_conf,
)


def _splitext(path: str) -> tuple[str, str]:
    return os.path.splitext(path)


def _sanitize_token(value: str) -> str:
    sanitized = re.sub(r"[^0-9a-zA-Z]+", "_", value).strip("_").lower()
    return sanitized or "default"


def build_vector_profile() -> dict[str, str | int | None]:
    provider = get_active_embedding_provider()
    model_name = rag_conf.get("embedding_model_name", "unknown")
    dimension = get_active_embedding_dimension()
    base_collection_name = chroma_conf["collection_name"]
    base_md5_store = os.getenv("WANLV_CHROMA_MD5_STORE", chroma_conf["md5_hex_store"])
    persist_directory = os.getenv(
        "WANLV_CHROMA_PERSIST_DIRECTORY",
        chroma_conf["persist_directory"],
    )

    # Preserve the existing 2560-dimension collection when switching back.
    if provider == "openai_compatible" and dimension == 2560:
        collection_name = base_collection_name
        md5_store = base_md5_store
        profile_key = "legacy_openai_compatible_2560"
    else:
        profile_key = f"{_sanitize_token(provider)}_{_sanitize_token(model_name)}_{dimension or 'unknown'}"
        collection_name = f"{base_collection_name}_{profile_key}"
        md5_base, md5_ext = _splitext(base_md5_store)
        md5_store = f"{md5_base}_{profile_key}{md5_ext}"

    return {
        "provider": provider,
        "model_name": model_name,
        "dimension": dimension,
        "profile_key": profile_key,
        "collection_name": collection_name,
        "persist_directory": persist_directory,
        "md5_store": md5_store,
    }
