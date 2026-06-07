"""
配置文件处理
yaml k:v
"""
from utils.path_tool import get_abs_path
import yaml


def load_rag_config(config_path: str = get_abs_path("config/rag.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_prompts_config(config_path: str = get_abs_path("config/prompts.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_chroma_config(config_path: str = get_abs_path("config/chroma.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_agent_config(config_path: str = get_abs_path("config/agent.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_mysql_config(config_path: str = get_abs_path("config/mysql.yml"), encoding: str = "utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


rag_conf = load_rag_config()
prompts_conf = load_prompts_config()
chroma_conf = load_chroma_config()
agent_conf = load_agent_config()
mysql_conf = load_mysql_config()


def get_active_embedding_provider() -> str:
    return rag_conf.get("embedding_provider", "local_huggingface")


def get_active_embedding_dimension() -> int | None:
    provider = get_active_embedding_provider()
    dimensions = rag_conf.get("embedding_dimensions", {})
    dimension = dimensions.get(provider)
    return None if dimension is None else int(dimension)

if __name__ == '__main__':
    print(type(rag_conf["tiktoken_enabled"]))
