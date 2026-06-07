"""
文件处理工具
"""
import os
import hashlib
from utils.logger_handler import logger
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader


def get_file_md5_hex(file_path: str):
    """
    获取文件的md5
    :param file_path: 文件路径
    :return: md5
    """
    if not os.path.exists(file_path):
        logger.error(f"[md5计算]文件不存在: {file_path}")
        return None
    if not os.path.isfile(file_path):
        logger.error(f"[md5计算]不是文件: {file_path}")
        return None

    md5_obj = hashlib.md5()
    chunk_size = 4096  # 4KB分片，避免内存溢出
    try:
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                md5_obj.update(chunk)

            md5 = md5_obj.hexdigest()
            return md5

    except Exception as e:
        logger.error(f"[md5计算]{file_path}文件读取错误: {str(e)}")
        return None


def listdir_with_allowed_type(path: str, allowed_types: tuple[str]):
    """
    列出指定目录下的文件，并筛选指定类型的文件
    :param path: 目录路径
    :param allowed_types: 允许的文件类型
    :return: 文件列表
    """
    files = []
    if not os.path.isdir(path):
        logger.error(f"[listdir_with_allowed_type]目录不存在: {path}")
        return allowed_types

    for f in os.listdir(path):
        if f.endswith(allowed_types):
            files.append(os.path.join(path, f))

    return tuple(files)


def pdf_loader(file_path: str, password: str = None) -> list[Document]:
    """
    加载pdf文件
    :param file_path: 文件路径
    :param password: 密码
    :return: 文档列表
    """
    return PyPDFLoader(file_path, password).load()


def text_loader(file_path: str) -> list[Document]:
    """
    加载txt文件
    :param file_path: 文件路径
    :return: 文档列表
    """
    return TextLoader(file_path,encoding="utf-8").load()
