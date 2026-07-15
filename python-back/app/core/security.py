from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.core.config import settings

PASSWORD_PREFIX = "pbkdf2"
PASSWORD_ITERATIONS = 65536
PASSWORD_KEY_LENGTH = 32
PASSWORD_SALT_LENGTH = 16


def encode_password(raw_password: str) -> str:
    salt = secrets.token_bytes(PASSWORD_SALT_LENGTH)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        raw_password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
        PASSWORD_KEY_LENGTH,
    )
    return (
        f"{PASSWORD_PREFIX}${PASSWORD_ITERATIONS}$"
        f"{base64.b64encode(salt).decode('utf-8').rstrip('=')}$"
        f"{base64.b64encode(password_hash).decode('utf-8').rstrip('=')}"
    )


def is_encoded_password(password: str | None) -> bool:
    return bool(password) and password.startswith(f"{PASSWORD_PREFIX}$")


def verify_password(raw_password: str, stored_password: str | None) -> bool:
    if not stored_password or not is_encoded_password(stored_password):
        return False
    try:
        _, iterations_text, salt_text, hash_text = stored_password.split("$")
        iterations = int(iterations_text)
        salt = _decode_base64_nopad(salt_text)
        expected_hash = _decode_base64_nopad(hash_text)
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            salt,
            iterations,
            len(expected_hash),
        )
        return hmac.compare_digest(expected_hash, actual_hash)
    except (TypeError, ValueError):
        return False


def create_access_token(claims: dict[str, Any]) -> str:
    expire_at = datetime.now(timezone.utc) + timedelta(milliseconds=settings.wanlv_jwt_ttl_ms)
    payload = dict(claims)
    payload["exp"] = expire_at
    return jwt.encode(payload, settings.wanlv_jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    payload = jwt.decode(token, settings.wanlv_jwt_secret, algorithms=["HS256"])
    return dict(payload)


def _decode_base64_nopad(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.b64decode(value + padding)

