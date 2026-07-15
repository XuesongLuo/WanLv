from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class UserDigitalProfileVO(BaseModel):
    id: int | None = None
    userId: int
    profileName: str | None = None
    interestTags: list[str] = []
    focusTopics: list[str] = []
    serviceNeeds: list[str] = []
    knowledgeGaps: list[str] = []
    travelStyle: str | None = None
    activityLevel: str | None = None
    sentimentTendency: str | None = None
    sentimentScoreAvg: Decimal | None = None
    profileScore: int | None = None
    sourceSessionCount: int | None = None
    lastAnalyzedDate: date | None = None
    profileJson: str | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class ProfilePageResultVO(BaseModel):
    total: int
    records: list[dict[str, Any]]

