from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.exceptions import AppException
from app.core.security import create_access_token, encode_password, is_encoded_password, verify_password
from app.domain.user.identity_utils import (
    hash_id_card_no,
    is_valid_id_card_no,
    mask_id_card_no,
    normalize_id_card_no,
    resolve_age,
    resolve_gender,
)
from app.domain.user.schemas import (
    AdminCreateRequest,
    AdminLoginRequest,
    AdminUserUpdateRequest,
    AdminUserVO,
    NormalUserLoginRequest,
    NormalUserRegisterRequest,
    NormalUserUpdateRequest,
    NormalUserVO,
    PageResultVO,
    PhoneCodeLoginRequest,
    PhoneCodeSendRequest,
    PhoneCodeSendVO,
    RealNameVerifyRequest,
    UserLoginVO,
)
from app.repositories.user_repository import UserRepository

PHONE_PATTERN = re.compile(r"^1[3-9]\d{9}$")
PHONE_CODE_EXPIRE_SECONDS = 300
PHONE_CODE_BOUND = 1_000_000
NICKNAME_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


@dataclass
class PhoneCodeCache:
    code: str
    expire_time: datetime
    used: bool = False

    def is_expired(self) -> bool:
        return not self.expire_time or self.expire_time <= datetime.now()


PHONE_CODE_CACHE: dict[str, PhoneCodeCache] = {}


class UserService:
    def __init__(self, session: Session) -> None:
        self.repository = UserRepository(session)

    def init_super_admin(self) -> str:
        existing = self.repository.get_admin_by_username("admin")
        if existing and not self._is_deleted(existing.get("deleted")):
            return "超级管理员已存在"

        now = datetime.now()
        admin_id = self.repository.insert_admin(
            {
                "username": "admin",
                "password": encode_password("123456"),
                "real_name": "系统超级管理员",
                "phone": "13800000000",
                "email": "admin@wanlv.com",
                "avatar_url": "https://example.com/admin.png",
                "role": "super_admin",
                "scenic_spot": "默认景区",
                "status": 1,
                "last_login_time": None,
                "remark": "由初始化接口自动生成",
                "deleted": 0,
                "create_time": now,
                "update_time": now,
            }
        )
        if not admin_id:
            raise AppException("超级管理员初始化失败")
        return "超级管理员初始化成功"

    def admin_login(self, payload: AdminLoginRequest) -> UserLoginVO:
        self._check_login_param(payload.username, payload.password, "管理员账号或密码不能为空")
        admin = self.repository.get_admin_by_username(payload.username)
        if not admin or self._is_deleted(admin.get("deleted")):
            raise AppException("管理员账号不存在")
        if self._is_disabled(admin.get("status")):
            raise AppException("管理员账号已被禁用")
        self._verify_admin_password(admin, payload.password)
        now = datetime.now()
        self.repository.update_admin_login_time(int(admin["id"]), now)
        admin["last_login_time"] = now
        return self._build_admin_login_vo(admin)

    def create_admin(self, payload: AdminCreateRequest, _: CurrentUser) -> UserLoginVO:
        self._check_login_param(payload.username, payload.password, "新管理员账号或密码不能为空")
        existing = self.repository.get_admin_by_username(payload.username)
        if existing and not self._is_deleted(existing.get("deleted")):
            raise AppException("管理员账号已存在")
        now = datetime.now()
        admin_id = self.repository.insert_admin(
            {
                "username": payload.username,
                "password": encode_password(payload.password),
                "real_name": self._default_if_blank(payload.realName, "普通管理员"),
                "phone": payload.phone,
                "email": payload.email,
                "avatar_url": payload.avatarUrl,
                "role": "admin",
                "scenic_spot": payload.scenicSpot,
                "status": 1,
                "last_login_time": None,
                "remark": payload.remark,
                "deleted": 0,
                "create_time": now,
                "update_time": now,
            }
        )
        created = self._require_admin_user(admin_id)
        return self._build_admin_login_vo(created)

    def register_normal_user(self, payload: NormalUserRegisterRequest) -> UserLoginVO:
        self._check_login_param(payload.username, payload.password, "普通用户账号或密码不能为空")
        existing = self.repository.get_normal_user_by_username(payload.username)
        if existing and not self._is_deleted(existing.get("deleted")):
            raise AppException("普通用户账号已存在")
        self._check_normal_phone_duplicate(payload.phone, None)
        now = datetime.now()
        user_id = self.repository.insert_normal_user(
            {
                "username": payload.username,
                "password": encode_password(payload.password),
                "nickname": self._default_if_blank(payload.nickname, payload.username),
                "phone": self._normalize_phone(payload.phone),
                "email": payload.email,
                "avatar_url": payload.avatarUrl,
                "gender": payload.gender,
                "age": payload.age,
                "interest_tags": payload.interestTags,
                "status": 1,
                "real_name_status": 0,
                "real_name": None,
                "id_card_masked": None,
                "id_card_hash": None,
                "real_name_time": None,
                "last_login_time": now,
                "deleted": 0,
                "create_time": now,
                "update_time": now,
            }
        )
        user = self._require_normal_user(user_id)
        return self._build_normal_login_vo(user)

    def send_normal_user_phone_code(self, payload: PhoneCodeSendRequest) -> PhoneCodeSendVO:
        phone = self._normalize_phone(payload.phone)
        self._check_phone(phone)
        code = f"{secrets.randbelow(PHONE_CODE_BOUND):06d}"
        expire_time = datetime.now() + timedelta(seconds=PHONE_CODE_EXPIRE_SECONDS)
        PHONE_CODE_CACHE[phone] = PhoneCodeCache(code=code, expire_time=expire_time)
        return PhoneCodeSendVO(
            phone=phone,
            code=code,
            expireSeconds=PHONE_CODE_EXPIRE_SECONDS,
            expireTime=expire_time,
        )

    def normal_phone_code_login(self, payload: PhoneCodeLoginRequest) -> UserLoginVO:
        phone = self._normalize_phone(payload.phone)
        self._check_phone(phone)
        if not payload.code.strip():
            raise AppException("验证码不能为空")
        self._verify_phone_code(phone, payload.code.strip())

        user = self.repository.get_normal_user_by_phone(phone)
        if not user:
            same_username_user = self.repository.get_normal_user_by_username(phone)
            if same_username_user:
                raise AppException("该手机号账号不可用")
            user = self._create_normal_user_by_phone(phone)
        if self._is_disabled(user.get("status")):
            raise AppException("普通用户账号已被禁用")
        now = datetime.now()
        self.repository.update_normal_login_time(int(user["id"]), now)
        user["last_login_time"] = now
        PHONE_CODE_CACHE.pop(phone, None)
        return self._build_normal_login_vo(user)

    def normal_login(self, payload: NormalUserLoginRequest) -> UserLoginVO:
        self._check_login_param(payload.username, payload.password, "普通用户账号或密码不能为空")
        user = self.repository.get_normal_user_by_username(payload.username)
        if not user or self._is_deleted(user.get("deleted")):
            raise AppException("普通用户账号不存在")
        if self._is_disabled(user.get("status")):
            raise AppException("普通用户账号已被禁用")
        self._verify_normal_password(user, payload.password)
        now = datetime.now()
        self.repository.update_normal_login_time(int(user["id"]), now)
        user["last_login_time"] = now
        return self._build_normal_login_vo(user)

    def verify_normal_user_real_name(self, payload: RealNameVerifyRequest) -> NormalUserVO:
        user = self._require_normal_user(payload.userId)
        if self._is_disabled(user.get("status")):
            raise AppException("普通用户账号已被禁用")

        normalized_id = normalize_id_card_no(payload.idCardNo)
        if not is_valid_id_card_no(normalized_id):
            self.repository.update_normal_user_real_name(
                payload.userId,
                {
                    "real_name_status": 2,
                    "real_name": payload.realName.strip(),
                    "id_card_masked": None,
                    "id_card_hash": None,
                    "gender": None,
                    "age": None,
                    "real_name_time": None,
                },
            )
            raise AppException("身份证号格式不正确")

        age = resolve_age(normalized_id)
        if age is None:
            self.repository.update_normal_user_real_name(
                payload.userId,
                {
                    "real_name_status": 2,
                    "real_name": payload.realName.strip(),
                    "id_card_masked": None,
                    "id_card_hash": None,
                    "gender": None,
                    "age": None,
                    "real_name_time": None,
                },
            )
            raise AppException("身份证出生日期不正确")

        id_card_hash = hash_id_card_no(normalized_id)
        existing = self.repository.get_normal_user_by_id_card_hash(id_card_hash)
        if existing and int(existing["id"]) != payload.userId:
            raise AppException("该身份证号已绑定其他账号")

        self.repository.update_normal_user_real_name(
            payload.userId,
            {
                "real_name_status": 1,
                "real_name": payload.realName.strip(),
                "id_card_masked": mask_id_card_no(normalized_id),
                "id_card_hash": id_card_hash,
                "gender": resolve_gender(normalized_id),
                "age": age,
                "real_name_time": datetime.now(),
            },
        )
        return self.get_normal_user_by_id(payload.userId)

    def update_admin_user(self, payload: AdminUserUpdateRequest) -> AdminUserVO:
        self._require_admin_user(payload.id)
        self._check_admin_username_duplicate(payload.username, payload.id)
        updates: dict[str, Any] = {}
        self._put_if_present(updates, "username", payload.username)
        self._put_if_present(updates, "real_name", payload.realName)
        self._put_if_present(updates, "phone", payload.phone)
        self._put_if_present(updates, "email", payload.email)
        self._put_if_present(updates, "avatar_url", payload.avatarUrl)
        self._put_if_present(updates, "role", payload.role)
        self._put_if_present(updates, "scenic_spot", payload.scenicSpot)
        self._put_if_present(updates, "remark", payload.remark)
        if payload.status is not None:
            updates["status"] = payload.status
        if payload.password:
            updates["password"] = encode_password(payload.password)
        if not updates:
            raise AppException("管理员更新内容不能为空")
        self.repository.update_admin(payload.id, updates)
        return self.get_admin_user_by_id(payload.id)

    def update_normal_user(self, payload: NormalUserUpdateRequest) -> NormalUserVO:
        existing = self._require_normal_user(payload.id)
        self._check_normal_username_duplicate(payload.username, payload.id)
        self._check_normal_phone_duplicate(payload.phone, payload.id)
        updates: dict[str, Any] = {}
        self._put_if_present(updates, "username", payload.username)
        self._put_if_present(updates, "nickname", payload.nickname)
        self._put_if_present(updates, "phone", self._normalize_phone(payload.phone))
        self._put_if_present(updates, "email", payload.email)
        self._put_if_present(updates, "avatar_url", payload.avatarUrl)
        self._put_if_present(updates, "interest_tags", payload.interestTags)
        if payload.gender is not None:
            updates["gender"] = payload.gender
        if payload.age is not None:
            updates["age"] = payload.age
        if payload.status is not None:
            updates["status"] = payload.status
        if payload.password:
            updates["password"] = encode_password(payload.password)
        if not updates:
            raise AppException("普通用户更新内容不能为空")
        self.repository.update_normal_user(int(existing["id"]), updates)
        return self.get_normal_user_by_id(payload.id)

    def get_admin_user_by_id(self, user_id: int) -> AdminUserVO:
        return self._build_admin_user_vo(self._require_admin_user(user_id))

    def delete_admin_user(self, user_id: int) -> None:
        admin = self._require_admin_user(user_id)
        if admin.get("role") == "super_admin":
            raise AppException("超级管理员不能删除")
        self.repository.logical_delete_admin(user_id)

    def get_normal_user_by_id(self, user_id: int) -> NormalUserVO:
        return self._build_normal_user_vo(self._require_normal_user(user_id))

    def delete_normal_user(self, user_id: int) -> None:
        self._require_normal_user(user_id)
        self.repository.logical_delete_normal_user(user_id)

    def page_admin_users(self, page_num: int, page_size: int) -> PageResultVO:
        page_num = self._normalize_page_num(page_num)
        page_size = self._normalize_page_size(page_size)
        total, rows = self.repository.list_admins((page_num - 1) * page_size, page_size)
        return PageResultVO(total=total, records=[self._build_admin_user_vo(row).model_dump() for row in rows])

    def page_normal_users(self, page_num: int, page_size: int) -> PageResultVO:
        page_num = self._normalize_page_num(page_num)
        page_size = self._normalize_page_size(page_size)
        total, rows = self.repository.list_normal_users((page_num - 1) * page_size, page_size)
        return PageResultVO(total=total, records=[self._build_normal_user_vo(row).model_dump() for row in rows])

    def _require_admin_user(self, user_id: int) -> dict[str, Any]:
        admin = self.repository.get_admin_by_id(user_id)
        if not admin or self._is_deleted(admin.get("deleted")):
            raise AppException("管理员用户不存在")
        return admin

    def _require_normal_user(self, user_id: int) -> dict[str, Any]:
        user = self.repository.get_normal_user_by_id(user_id)
        if not user or self._is_deleted(user.get("deleted")):
            raise AppException("普通用户不存在")
        return user

    def _check_login_param(self, username: str, password: str, message: str) -> None:
        if not username or not username.strip() or not password or not password.strip():
            raise AppException(message)

    def _normalize_phone(self, phone: str | None) -> str | None:
        return phone.strip() if phone and phone.strip() else None

    def _check_phone(self, phone: str | None) -> None:
        if not phone:
            raise AppException("手机号不能为空")
        if not PHONE_PATTERN.match(phone):
            raise AppException("手机号格式不正确")

    def _check_normal_phone_duplicate(self, phone: str | None, current_id: int | None) -> None:
        normalized = self._normalize_phone(phone)
        if not normalized:
            return
        self._check_phone(normalized)
        existing = self.repository.get_normal_user_by_phone(normalized)
        if existing and (current_id is None or int(existing["id"]) != current_id):
            raise AppException("手机号已绑定其他普通用户账号")

    def _check_admin_username_duplicate(self, username: str | None, current_id: int | None) -> None:
        if not username or not username.strip():
            return
        existing = self.repository.get_admin_by_username(username.strip())
        if existing and (current_id is None or int(existing["id"]) != current_id) and not self._is_deleted(existing.get("deleted")):
            raise AppException("管理员账号已存在")

    def _check_normal_username_duplicate(self, username: str | None, current_id: int | None) -> None:
        if not username or not username.strip():
            return
        existing = self.repository.get_normal_user_by_username(username.strip())
        if existing and (current_id is None or int(existing["id"]) != current_id) and not self._is_deleted(existing.get("deleted")):
            raise AppException("普通用户账号已存在")

    def _verify_admin_password(self, admin: dict[str, Any], raw_password: str) -> None:
        stored = admin.get("password")
        if is_encoded_password(stored):
            if not verify_password(raw_password, stored):
                raise AppException("管理员账号或密码错误")
            return
        if raw_password != stored:
            raise AppException("管理员账号或密码错误")
        encoded = encode_password(raw_password)
        self.repository.update_admin(int(admin["id"]), {"password": encoded})
        admin["password"] = encoded

    def _verify_normal_password(self, user: dict[str, Any], raw_password: str) -> None:
        stored = user.get("password")
        if not stored:
            raise AppException("当前账号未设置密码，请使用验证码登录或先设置密码")
        if is_encoded_password(stored):
            if not verify_password(raw_password, stored):
                raise AppException("普通用户账号或密码错误")
            return
        if raw_password != stored:
            raise AppException("普通用户账号或密码错误")
        encoded = encode_password(raw_password)
        self.repository.update_normal_user(int(user["id"]), {"password": encoded})
        user["password"] = encoded

    def _verify_phone_code(self, phone: str, code: str) -> None:
        cache = PHONE_CODE_CACHE.get(phone)
        if not cache:
            raise AppException("请先获取验证码")
        if cache.is_expired():
            PHONE_CODE_CACHE.pop(phone, None)
            raise AppException("验证码已过期，请重新获取")
        if cache.used:
            raise AppException("验证码已使用，请重新获取")
        if cache.code != code:
            raise AppException("验证码错误")
        cache.used = True

    def _create_normal_user_by_phone(self, phone: str) -> dict[str, Any]:
        now = datetime.now()
        user_id = self.repository.insert_normal_user(
            {
                "username": phone,
                "password": None,
                "nickname": "用户" + self._random_nickname_suffix(),
                "phone": phone,
                "email": None,
                "avatar_url": None,
                "gender": None,
                "age": None,
                "interest_tags": None,
                "status": 1,
                "real_name_status": 0,
                "real_name": None,
                "id_card_masked": None,
                "id_card_hash": None,
                "real_name_time": None,
                "last_login_time": now,
                "deleted": 0,
                "create_time": now,
                "update_time": now,
            }
        )
        return self._require_normal_user(user_id)

    def _random_nickname_suffix(self) -> str:
        return "".join(secrets.choice(NICKNAME_CHARS) for _ in range(6))

    def _is_deleted(self, deleted: Any) -> bool:
        return deleted == 1

    def _is_disabled(self, status: Any) -> bool:
        return status == 0

    def _default_if_blank(self, value: str | None, default_value: str) -> str:
        return value.strip() if value and value.strip() else default_value

    def _normalize_page_num(self, page_num: int | None) -> int:
        return page_num if page_num and page_num > 0 else 1

    def _normalize_page_size(self, page_size: int | None) -> int:
        return page_size if page_size and page_size > 0 else 10

    def _put_if_present(self, target: dict[str, Any], key: str, value: Any) -> None:
        if value is None:
            return
        if isinstance(value, str):
            if value.strip():
                target[key] = value.strip()
            return
        target[key] = value

    def _build_admin_login_vo(self, admin: dict[str, Any]) -> UserLoginVO:
        return UserLoginVO(
            id=int(admin["id"]),
            username=str(admin["username"]),
            displayName=self._default_if_blank(admin.get("real_name"), str(admin["username"])),
            userType="admin",
            role=str(admin.get("role") or "admin"),
            status=admin.get("status"),
            realNameStatus=None,
            token=create_access_token(
                {
                    "userId": int(admin["id"]),
                    "username": str(admin["username"]),
                    "userType": "admin",
                    "role": str(admin.get("role") or "admin"),
                }
            ),
            lastLoginTime=admin.get("last_login_time"),
        )

    def _build_normal_login_vo(self, user: dict[str, Any]) -> UserLoginVO:
        return UserLoginVO(
            id=int(user["id"]),
            username=str(user["username"]),
            displayName=self._default_if_blank(user.get("nickname"), str(user["username"])),
            userType="normal",
            role="normal_user",
            status=user.get("status"),
            realNameStatus=user.get("real_name_status"),
            token=create_access_token(
                {
                    "userId": int(user["id"]),
                    "username": str(user["username"]),
                    "userType": "normal",
                    "role": "normal_user",
                }
            ),
            lastLoginTime=user.get("last_login_time"),
        )

    def _build_admin_user_vo(self, admin: dict[str, Any]) -> AdminUserVO:
        return AdminUserVO(
            id=int(admin["id"]),
            username=str(admin["username"]),
            realName=admin.get("real_name"),
            phone=admin.get("phone"),
            email=admin.get("email"),
            avatarUrl=admin.get("avatar_url"),
            role=admin.get("role"),
            scenicSpot=admin.get("scenic_spot"),
            status=admin.get("status"),
            lastLoginTime=admin.get("last_login_time"),
            remark=admin.get("remark"),
            createTime=admin.get("create_time"),
            updateTime=admin.get("update_time"),
        )

    def _build_normal_user_vo(self, user: dict[str, Any]) -> NormalUserVO:
        return NormalUserVO(
            id=int(user["id"]),
            username=str(user["username"]),
            nickname=user.get("nickname"),
            phone=user.get("phone"),
            email=user.get("email"),
            avatarUrl=user.get("avatar_url"),
            gender=user.get("gender"),
            age=user.get("age"),
            interestTags=user.get("interest_tags"),
            status=user.get("status"),
            realNameStatus=user.get("real_name_status"),
            realName=user.get("real_name"),
            idCardMasked=user.get("id_card_masked"),
            realNameTime=user.get("real_name_time"),
            lastLoginTime=user.get("last_login_time"),
            createTime=user.get("create_time"),
            updateTime=user.get("update_time"),
        )
