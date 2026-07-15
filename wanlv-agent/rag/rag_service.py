"""
总结服务类：用户提问，搜索参考资料，将提问和参考资料提交给模型，让模型总结回复
"""
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from model.factory import chat_mod
from rag.vector_store import get_vector_store_service
from utils.logger_handler import logger
from utils.prompt_loader import load_rag_prompts
from utils.runtime_context import get_runtime_context
from utils.vector_bootstrap import get_active_vector_collection_state


def print_prompt(prompt):
    print("=" * 20)
    print(prompt.to_string())
    print("=" * 20)
    return prompt


class RagSummarizeService(object):
    def __init__(self):
        self.vector_store = get_vector_store_service()
        self.retriever = self.vector_store.get_retriever()
        self.prompt_text = load_rag_prompts()
        self.prompt_template = PromptTemplate.from_template(self.prompt_text)
        self.model = chat_mod
        self.chain = self._init_chain()

    def _init_chain(self):
        chain = self.prompt_template | self.model | StrOutputParser()
        return chain

    def retriever_docs(self, query: str) -> list[Document]:
        _, context_docs = self._retrieve_documents(query)
        return context_docs

    def build_knowledge_context(self, query: str, max_chars: int = 8000) -> str | None:
        retrieval_query, context_docs = self._retrieve_documents(query)
        if not context_docs:
            return None

        parts = [f"【当前景区知识库检索结果｜检索词：{retrieval_query}】"]
        remaining = max_chars - len(parts[0])
        for index, document in enumerate(context_docs, start=1):
            source = str(document.metadata.get("source_id") or document.metadata.get("source") or "unknown")
            content = document.page_content.strip()
            block = f"\n\n资料{index}（来源：{source}）：\n{content}"
            if len(block) > remaining:
                block = block[: max(remaining, 0)]
            if block:
                parts.append(block)
                remaining -= len(block)
            if remaining <= 0:
                break
        return "".join(parts)

    def rag_summarize(self, query: str) -> str:
        retrieval_query, context_docs = self._retrieve_documents(query)
        if not context_docs:
            logger.warning("[RAG retrieval] no documents found; skip summary model: query=%s", retrieval_query)
            return "我不知道"

        context = ""
        counter = 0
        for doc in context_docs:
            counter += 1
            context += f"【参考资料{counter}】: 参考资料：{doc.page_content} | 参考元数据：{doc.metadata}\n"

        return self.chain.invoke(
            {
                "input": retrieval_query,
                "context": context,
            }
        )

    def _retrieve_documents(self, query: str) -> tuple[str, list[Document]]:
        retrieval_query = self.build_retrieval_query(query)
        context_docs = list(self.retriever.invoke(retrieval_query))
        state = get_active_vector_collection_state()
        logger.info(
            "[RAG retrieval] query=%s collection=%s collection_count=%s retrieved_count=%s",
            retrieval_query,
            state.collection_name,
            state.count,
            len(context_docs),
        )
        for index, document in enumerate(context_docs, start=1):
            source = str(document.metadata.get("source_id") or document.metadata.get("source") or "unknown")
            preview = " ".join(document.page_content.split())[:180]
            logger.info(
                "[RAG retrieval] result=%s source=%s preview=%s",
                index,
                source,
                preview,
            )
        return retrieval_query, context_docs

    def build_retrieval_query(self, query: str) -> str:
        runtime_context = get_runtime_context()
        retrieval_prefix = str(
            runtime_context.get("retrieval_prefix") or runtime_context.get("scenic_area_name") or ""
        ).strip()
        normalized_query = (query or "").strip()
        if not retrieval_prefix or not normalized_query:
            return normalized_query
        if retrieval_prefix in normalized_query:
            return normalized_query
        return f"{retrieval_prefix} {normalized_query}"


if __name__ == '__main__':
    rag = RagSummarizeService()

    print(rag.rag_summarize("小户型适合哪些扫地机器人"))
