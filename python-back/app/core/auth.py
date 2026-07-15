from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.security import decode_access_token


@dataclass
class CurrentUser:
    user_id: int
    username: str
    user_type: str
    role: str


def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    if not authorization:
        raise AppException("请先登录", code=401)

    prefix = f"{settings.wanlv_jwt_token_prefix} "
    if not authorization.startswith(prefix):
        raise AppException("登录凭证格式不正确", code=401)

    token = authorization[len(prefix):].strip()
    if not token:
        raise AppException("请先登录", code=401)

    try:
        payload = decode_access_token(token)
    except Exception:
        raise AppException("登录状态已失效，请重新登录", code=401)

    user_id = payload.get("userId")
    username = payload.get("username")
    user_type = payload.get("userType")
    role = payload.get("role")
    if user_id is None or not username or not user_type or not role:
        raise AppException("登录状态无效，请重新登录", code=401)

    return CurrentUser(
        user_id=int(user_id),
        username=str(username),
        user_type=str(user_type),
        role=str(role),
    )


def require_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.user_type != "admin":
        raise AppException("没有权限访问该资源", code=403)
    return current_user


def require_super_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.user_type != "admin" or current_user.role != "super_admin":
        raise AppException("仅超级管理员可执行该操作", code=403)
    return current_user


def require_self_or_admin(target_user_id: int, current_user: CurrentUser) -> CurrentUser:
    if current_user.user_type == "admin":
        return current_user
    if current_user.user_id != target_user_id:
        raise AppException("没有权限访问该资源", code=403)
    return current_user


def require_self(target_user_id: int, current_user: CurrentUser) -> CurrentUser:
    if current_user.user_id != target_user_id:
        raise AppException("只能操作自己的数据", code=403)
    return current_user

