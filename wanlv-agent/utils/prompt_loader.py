"""
提示词加载工具
"""
from functools import lru_cache

from utils.config_handler import prompts_conf
from utils.path_tool import get_abs_path
from utils.logger_handler import logger


def _read_prompt_file(prompt_path: str) -> str:
    return open(get_abs_path(prompt_path), "r", encoding="utf-8").read()


@lru_cache(maxsize=32)
def load_prompt_by_path(prompt_path: str) -> str:
    """按 UTF-8 读取提示词文件，并缓存 Markdown 模块内容。"""
    try:
        return _read_prompt_file(prompt_path)
    except FileNotFoundError as e:
        logger.error(f"[load_prompt_by_path]文件不存在: {get_abs_path(prompt_path)}")
        raise e


def load_rag_prompts():
    try:
        rag_prompt_path = prompts_conf["rag_summarize_prompt_path"]
    except KeyError as e:
        logger.error(f"[load_rag_prompts]在yml配置项中没有rag_summarize_prompt_path配置项")
        raise e

    return load_prompt_by_path(rag_prompt_path)


def load_session_analysis_prompt():
    try:
        session_analysis_prompt_path = prompts_conf["session_analysis_prompt_path"]
    except KeyError as e:
        logger.error("[load_session_analysis_prompt]在yml配置项中没有session_analysis_prompt_path配置项")
        raise e

    return load_prompt_by_path(session_analysis_prompt_path)


def build_dynamic_system_prompt(query: str = "", context: dict | None = None) -> str:
    """根据用户问题和运行上下文动态拼接系统提示词。"""
    context = context or {}
    selected_modules = select_prompt_modules(query=query, context=context)
    system_prompt_conf = get_system_prompt_config()

    try:
        prompt_parts = [load_prompt_by_path(system_prompt_conf["base_prompt_path"])]
        modules_conf = system_prompt_conf.get("modules", {})
        for module_name in selected_modules:
            module_conf = modules_conf.get(module_name, {})
            module_path = module_conf.get("path")
            if module_path:
                prompt_parts.append(load_prompt_by_path(module_path))
        return "\n\n---\n\n".join(part.strip() for part in prompt_parts if part and part.strip())
    except Exception as e:
        logger.error(f"[build_dynamic_system_prompt]动态提示词拼接失败: {e}")
        raise e


def select_prompt_modules(query: str = "", context: dict | None = None) -> list[str]:
    """重点：只加载当前场景需要的提示词模块，避免每轮都塞入完整大提示词。"""
    system_prompt_conf = get_system_prompt_config()
    selected = set(match_prompt_modules(query=query, context=context))

    if not selected:
        selected.update(system_prompt_conf.get("default_modules", ["rag_qa"]))

    return _sort_prompt_modules(selected, system_prompt_conf)


def match_prompt_modules(query: str = "", context: dict | None = None) -> list[str]:
    """Return only modules explicitly matched by the current request."""
    context = context or {}
    query_text = f"{query or ''}\n{context.get('prompt_routing_hint') or ''}"
    system_prompt_conf = get_system_prompt_config()
    modules_conf = system_prompt_conf.get("modules", {})
    selected = {
        module_name
        for module_name, module_conf in modules_conf.items()
        if any(keyword and keyword in query_text for keyword in module_conf.get("keywords", []))
    }

    if "route_recommend" in selected:
        # Route suggestions must also be grounded in scenic-area knowledge.
        selected.add("rag_qa")

    return _sort_prompt_modules(selected, system_prompt_conf)


def requires_knowledge_retrieval(query: str = "", context: dict | None = None) -> bool:
    return "rag_qa" in match_prompt_modules(query=query, context=context)


def _sort_prompt_modules(selected: set[str], system_prompt_conf: dict) -> list[str]:
    modules_conf = system_prompt_conf.get("modules", {})
    return sorted(
        selected,
        key=lambda name: modules_conf.get(name, {}).get("priority", 100),
    )


def get_system_prompt_config() -> dict:
    """获取系统提示词配置；系统提示词统一收敛到 config/prompts.yml。"""
    system_prompt_conf = prompts_conf.get("system_prompt")
    if not isinstance(system_prompt_conf, dict):
        raise KeyError("[get_system_prompt_config]config/prompts.yml 中缺少 system_prompt 配置")
    return system_prompt_conf


if __name__ == '__main__':
    print(build_dynamic_system_prompt("介绍一下灵山梵宫"))
