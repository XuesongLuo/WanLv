from __future__ import annotations

import hashlib
from datetime import date, datetime

ID_CARD_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
ID_CARD_CHECK_CODES = ["1", "0", "X", "9", "8", "7", "6", "5", "4", "3", "2"]


def normalize_id_card_no(id_card_no: str | None) -> str | None:
    return id_card_no.strip().upper() if id_card_no and id_card_no.strip() else None


def is_valid_id_card_no(id_card_no: str | None) -> bool:
    normalized = normalize_id_card_no(id_card_no)
    if not normalized or len(normalized) != 18 or not normalized[:-1].isdigit() or normalized[-1] not in "0123456789X":
        return False
    total = sum(int(normalized[index]) * ID_CARD_WEIGHTS[index] for index in range(17))
    return ID_CARD_CHECK_CODES[total % 11] == normalized[-1]


def mask_id_card_no(id_card_no: str | None) -> str | None:
    normalized = normalize_id_card_no(id_card_no)
    if not normalized or len(normalized) < 10:
        return normalized
    return normalized[:6] + "********" + normalized[-4:]


def hash_id_card_no(id_card_no: str | None) -> str | None:
    normalized = normalize_id_card_no(id_card_no)
    if not normalized:
        return None
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def resolve_gender(id_card_no: str | None) -> int | None:
    normalized = normalize_id_card_no(id_card_no)
    if not normalized or len(normalized) < 17 or not normalized[16].isdigit():
        return None
    return 1 if int(normalized[16]) % 2 == 1 else 2


def resolve_age(id_card_no: str | None) -> int | None:
    normalized = normalize_id_card_no(id_card_no)
    if not normalized or len(normalized) < 14:
        return None
    try:
        birthday = datetime.strptime(normalized[6:14], "%Y%m%d").date()
    except ValueError:
        return None
    today = date.today()
    if birthday > today:
        return None
    age = today.year - birthday.year
    if (today.month, today.day) < (birthday.month, birthday.day):
        age -= 1
    return age

