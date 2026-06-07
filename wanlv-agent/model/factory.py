import os
from abc import ABC, abstractmethod
from typing import Optional

from huggingface_hub import snapshot_download
from langchain_core.embeddings import Embeddings
from langchain_community.chat_models.openai import BaseChatModel
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_openai.embeddings import OpenAIEmbeddings  # 核心
from langchain_openai import ChatOpenAI  # 核心
from utils.config_handler import rag_conf
from utils.path_tool import get_abs_path


class BaseModelFactory(ABC):
    @abstractmethod
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        pass


class ChatModelFactory(BaseModelFactory):
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        return ChatOpenAI(
            model=rag_conf["chat_model_name"],
            api_key=rag_conf["chat_model_api_key"],
            base_url=rag_conf["chat_model_base_url"],
        )


class EmbeddingsFactory(BaseModelFactory):
    @staticmethod
    def _resolve_project_model_path() -> str | None:
        local_path = rag_conf.get("embedding_model_local_path")
        if not local_path:
            return None

        abs_path = get_abs_path(local_path)
        if os.path.exists(abs_path):
            return abs_path

        return None

    @classmethod
    def _resolve_local_huggingface_model_path(cls, model_name: str) -> str:
        project_model_path = cls._resolve_project_model_path()
        if project_model_path:
            return project_model_path

        try:
            return snapshot_download(repo_id=model_name, local_files_only=True)
        except Exception:
            return model_name

    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        provider = rag_conf.get("embedding_provider", "local_huggingface")

        if provider == "local_huggingface":
            model_kwargs = dict(rag_conf.get("embedding_model_kwargs", {}))
            encode_kwargs = rag_conf.get("embedding_encode_kwargs", {})
            model_name = rag_conf["embedding_model_name"]
            resolved_model_name = self._resolve_local_huggingface_model_path(model_name)

            if resolved_model_name != model_name or os.path.exists(resolved_model_name):
                model_kwargs.setdefault("local_files_only", True)

            return HuggingFaceEmbeddings(
                model_name=resolved_model_name,
                model_kwargs=model_kwargs,
                encode_kwargs=encode_kwargs,
            )

        if provider == "openai_compatible":
            return OpenAIEmbeddings(
                model=rag_conf["embedding_model_name"],
                openai_api_key=rag_conf["embedding_model_api_key"],
                base_url=rag_conf["embedding_model_base_url"],
                check_embedding_ctx_length=rag_conf["check_embedding_ctx_length"],
                tiktoken_enabled=rag_conf["tiktoken_enabled"],
            )

        raise ValueError(f"不支持的 embedding_provider: {provider}")


chat_mod = ChatModelFactory().generator()
embeddings_mod = EmbeddingsFactory().generator()
