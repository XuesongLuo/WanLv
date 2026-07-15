import os
import sys
from threading import Lock
from pathlib import Path

if __package__ in (None, ""):
    project_root = Path(__file__).resolve().parent.parent
    project_root_str = str(project_root)
    if project_root_str not in sys.path:
        sys.path.insert(0, project_root_str)

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from model.factory import embeddings_mod
from rag.knowledge_sources import get_knowledge_source_provider
from utils.config_handler import chroma_conf
from utils.logger_handler import logger
from utils.path_tool import get_abs_path
from utils.vector_profile import build_vector_profile


_vector_store_service: "VectorStoreService | None" = None
_vector_store_service_lock = Lock()


class VectorStoreService:
    def __init__(self):
        self.vector_profile = build_vector_profile()
        persist_directory = get_abs_path(self.vector_profile["persist_directory"])
        try:
            self.vector_store = Chroma(
                collection_name=self.vector_profile["collection_name"],
                persist_directory=persist_directory,
                embedding_function=embeddings_mod,
            )
        except Exception as exc:
            logger.error(
                "[vector store] failed to open persist directory: %s",
                persist_directory,
                exc_info=True,
            )
            raise RuntimeError(
                "Chroma 向量库初始化失败。"
                f"persist_directory={persist_directory}。"
                "如果这里之前被异常中断过，请先关闭占用该目录的 Python 进程，"
                "再备份并删除该目录后重新初始化。"
            ) from exc
        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=chroma_conf["chunk_size"],
            chunk_overlap=chroma_conf["chunk_overlap"],
            separators=chroma_conf["separators"],
            length_function=len,
        )
        logger.info(
            "[vector store] provider=%s model=%s dimension=%s collection=%s md5_store=%s",
            self.vector_profile["provider"],
            self.vector_profile["model_name"],
            self.vector_profile["dimension"],
            self.vector_profile["collection_name"],
            self.vector_profile["md5_store"],
        )

    def get_retriever(self):
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf["k"]})

    def load_document(self):
        md5_store_path = get_abs_path(self.vector_profile["md5_store"])

        def check_md5_hex(md5_for_check: str):
            if not os.path.exists(md5_store_path):
                open(md5_store_path, "w", encoding="utf-8").close()
                return False

            with open(md5_store_path, "r", encoding="utf-8") as file_obj:
                md5_hex_list = [line.strip() for line in file_obj.readlines()]
                return md5_for_check in md5_hex_list

        def save_md5_hex(md5_for_save: str):
            with open(md5_store_path, "a", encoding="utf-8") as file_obj:
                file_obj.write(md5_for_save + "\n")

        knowledge_source = get_knowledge_source_provider()
        for source_document in knowledge_source.iter_documents():
            if check_md5_hex(source_document.content_hash):
                logger.info("[load knowledge] skip processed source: %s", source_document.source_id)
                continue

            try:
                documents: list[Document] = source_document.documents
                if not documents:
                    logger.warning("[load knowledge] empty source content: %s", source_document.source_id)
                    continue

                spliter_document: list[Document] = self.spliter.split_documents(documents)
                if not spliter_document:
                    logger.warning("[load knowledge] no chunks after split: %s", source_document.source_id)
                    continue

                self.vector_store.add_documents(spliter_document)
                save_md5_hex(source_document.content_hash)
                logger.info(
                    "[load knowledge] processed source: provider=%s source=%s",
                    knowledge_source.provider_name,
                    source_document.source_id,
                )
            except Exception as exc:
                logger.error("[load knowledge] failed for %s: %s", source_document.source_id, str(exc), exc_info=True)
                continue


def get_vector_store_service() -> VectorStoreService:
    global _vector_store_service
    if _vector_store_service is None:
        with _vector_store_service_lock:
            if _vector_store_service is None:
                _vector_store_service = VectorStoreService()
    return _vector_store_service


if __name__ == "__main__":
    vs = get_vector_store_service()
    vs.load_document()
