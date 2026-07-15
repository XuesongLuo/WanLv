import os
from urllib.parse import unquote

from fastapi import APIRouter, File, UploadFile

from agent_service.api.runtime import ensure_feature_enabled
from utils.config_handler import chroma_conf
from utils.logger_handler import logger
from utils.path_tool import get_abs_path

router = APIRouter()


def get_upload_file_ext(raw_filename: str | None) -> str:
    _, ext = os.path.splitext(unquote(raw_filename or ""))
    return ext.lower().lstrip(".")


def build_upload_filename(index: int, file_ext: str) -> str:
    return f"knowledge_{index + 1}.{file_ext}"


@router.post("/knowledge/upload")
async def upload_knowledge_documents(files: list[UploadFile] = File(...)):
    ensure_feature_enabled("knowledge-upload")
    try:
        data_dir = get_abs_path(chroma_conf["data_path"])
        os.makedirs(data_dir, exist_ok=True)

        allowed_types = {file_type.lower().lstrip(".") for file_type in chroma_conf["allow_knowledge_file_type"]}
        saved_files = []
        rejected_files = []

        for index, file in enumerate(files):
            file_ext = get_upload_file_ext(file.filename)
            if file_ext not in allowed_types:
                rejected_files.append(file.filename or "unnamed-file")
                continue

            filename = build_upload_filename(index, file_ext)
            file_path = os.path.join(data_dir, filename)
            with open(file_path, "wb") as f:
                f.write(await file.read())
            saved_files.append(filename)

        if not saved_files:
            return {
                "code": 400,
                "message": "没有符合格式的知识库文档。",
                "saved_files": saved_files,
                "rejected_files": rejected_files,
            }

        return {
            "code": 200,
            "message": "知识库文档上传成功。",
            "saved_files": saved_files,
            "rejected_files": rejected_files,
        }
    except Exception as exc:
        logger.exception("知识库文档上传失败")
        return {
            "code": 500,
            "message": f"知识库文档上传失败: {exc}",
            "saved_files": [],
            "rejected_files": [],
        }
