"""
后端 HTTP 请求工具
"""
import json
from typing import Any

import httpx

from utils.logger_handler import logger


class HttpRequestError(Exception):
    """HTTP 请求失败时抛出的异常。"""


def _clean_params(params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    if not params:
        return None
    return {key: value for key, value in params.items() if value is not None}


def _build_url(base_url: str, path: str, params: dict[str, Any] | None = None) -> str:
    base = base_url.rstrip("/")
    uri = path if path.startswith("/") else f"/{path}"
    url = f"{base}{uri}"

    clean_params = _clean_params(params)
    if clean_params:
        query = str(httpx.QueryParams(clean_params))
        url = f"{url}?{query}"

    return url


def request_json(
        method: str,
        base_url: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int | float = 10,
) -> dict[str, Any]:
    """
    发送 JSON HTTP 请求并返回后端 JSON 响应。
    """
    url = _build_url(base_url, path, params)
    request_headers = {
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
    }
    if headers:
        request_headers.update(headers)
    logger.info(f"[http request] {method.upper()} {url}")

    try:
        # 使用 httpx 统一发送请求，params/json 交给库处理编码和序列化。
        response = httpx.request(
            method=method.upper(),
            url=_build_url(base_url, path),
            params=_clean_params(params),
            json=json_body,
            headers=request_headers,
            timeout=timeout,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        response_body = e.response.text
        status_code = e.response.status_code
        logger.error(f"[http request] HTTP请求失败: status={status_code}, body={response_body}")
        raise HttpRequestError(f"HTTP请求失败，状态码：{status_code}，响应：{response_body}") from e
    except httpx.TimeoutException as e:
        logger.error(f"[http request] 后端服务请求超时: {e}")
        raise HttpRequestError("后端服务请求超时") from e
    except httpx.RequestError as e:
        logger.error(f"[http request] 后端服务连接失败: {e}")
        raise HttpRequestError(f"后端服务连接失败：{e}") from e

    try:
        return response.json() if response.content else {}
    except json.JSONDecodeError as e:
        response_body = response.text
        logger.error(f"[http request] 后端响应不是合法JSON: {response_body}")
        raise HttpRequestError(f"后端响应不是合法JSON：{response_body}") from e
