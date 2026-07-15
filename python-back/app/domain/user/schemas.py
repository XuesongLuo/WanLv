from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AdminLoginRequest(BaseModel):
    username: str
    password: str


class AdminCreateRequest(BaseModel):
    username: str
    password: str
    realName: str | None = None
    phone: str | None = None
    email: str | None = None
    avatarUrl: str | None = None
    scenicSpot: str | None = None
    remark: str | None = None
    operatorUsername: str | None = None


class NormalUserRegisterRequest(BaseModel):
    username: str
    password: str
    nickname: str | None = None
    phone: str | None = None
    email: str | None = None
    avatarUrl: str | None = None
    gender: int | None = None
    age: int | None = None
    interestTags: str | None = None


class NormalUserLoginRequest(BaseModel):
    username: str
    password: str


class PhoneCodeSendRequest(BaseModel):
    phone: str


class PhoneCodeLoginRequest(BaseModel):
    phone: str
    code: str


class RealNameVerifyRequest(BaseModel):
    userId: int
    realName: str
    idCardNo: str


class AdminUserUpdateRequest(BaseModel):
    id: int
    username: str | None = None
    password: str | None = None
    realName: str | None = None
    phone: str | None = None
    email: str | None = None
    avatarUrl: str | None = None
    role: str | None = None
    scenicSpot: str | None = None
    status: int | None = None
    remark: str | None = None


class NormalUserUpdateRequest(BaseModel):
    id: int
    username: str | None = None
    password: str | None = None
    nickname: str | None = None
    phone: str | None = None
    email: str | None = None
    avatarUrl: str | None = None
    gender: int | None = None
    age: int | None = None
    interestTags: str | None = None
    status: int | None = None


class UserLoginVO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    displayName: str
    userType: str
    role: str
    status: int | None = None
    realNameStatus: int | None = None
    token: str
    lastLoginTime: datetime | None = None


class AdminUserVO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    realName: str | None = None
    phone: str | None = None
    email: str | None = None
    avatarUrl: str | None = None
    role: str | None = None
    scenicSpot: str | None = None
    status: int | None = None
    lastLoginTime: datetime | None = None
    remark: str | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class NormalUserVO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    nickname: str | None = None
    phone: str | None = None
    email: str | None = None
    avatarUrl: str | None = None
    gender: int | None = None
    age: int | None = None
    interestTags: str | None = None
    status: int | None = None
    realNameStatus: int | None = None
    realName: str | None = None
    idCardMasked: str | None = None
    realNameTime: datetime | None = None
    lastLoginTime: datetime | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class PhoneCodeSendVO(BaseModel):
    phone: str
    code: str
    expireSeconds: int
    expireTime: datetime


class PageResultVO(BaseModel):
    total: int
    records: list[Any]

