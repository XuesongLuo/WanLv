from datetime import date, datetime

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
    sentimentScoreAvg: float | None = None
    profileScore: int | None = None
    sourceSessionCount: int = 0
    lastAnalyzedDate: date | None = None
    profileJson: dict | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None
