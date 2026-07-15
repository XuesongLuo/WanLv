from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.domain.profile.schemas import ProfilePageResultVO, UserDigitalProfileVO
from app.repositories.profile_repository import ProfileRepository


class ProfileService:
    def __init__(self, session: Session) -> None:
        self.repository = ProfileRepository(session)

    def get_by_user_id(self, user_id: int) -> UserDigitalProfileVO:
        if user_id is None:
            raise AppException("用户ID不能为空")
        profile = self.repository.get_by_user_id(user_id)
        if not profile:
            raise AppException("用户数字画像不存在", code=404)
        return self._build_profile_vo(profile)

    def list_profiles(self, page_num: int, page_size: int) -> ProfilePageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.list_profiles(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
        )
        return ProfilePageResultVO(
            total=total,
            records=[self._build_profile_vo(row).model_dump() for row in rows],
        )

    def _build_profile_vo(self, row: dict[str, Any]) -> UserDigitalProfileVO:
        return UserDigitalProfileVO(
            id=row.get("id"),
            userId=row["user_id"],
            profileName=row.get("profile_name"),
            interestTags=self._parse_tag_list(row.get("interest_tags")),
            focusTopics=self._parse_tag_list(row.get("focus_topics")),
            serviceNeeds=self._parse_tag_list(row.get("service_needs")),
            knowledgeGaps=self._parse_tag_list(row.get("knowledge_gaps")),
            travelStyle=row.get("travel_style"),
            activityLevel=row.get("activity_level"),
            sentimentTendency=row.get("sentiment_tendency"),
            sentimentScoreAvg=row.get("sentiment_score_avg"),
            profileScore=row.get("profile_score"),
            sourceSessionCount=row.get("source_session_count"),
            lastAnalyzedDate=row.get("last_analyzed_date"),
            profileJson=row.get("profile_json"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _parse_tag_list(self, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                pass
            normalized = text.replace("，", ",").replace("、", ",").replace("/", ",")
            return [item.strip() for item in normalized.split(",") if item.strip()]
        return []

