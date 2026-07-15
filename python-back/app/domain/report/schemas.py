from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class SessionAnalysisTriggerRequest(BaseModel):
    userId: int | None = None
    reportDate: date | None = None
    sessionId: str | None = None
    forceReanalyze: bool | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None


class AgentChatRequest(BaseModel):
    query: str
    sessionId: str | None = None
    userName: str | None = None
    userId: int
    reportDate: str | None = None
    scenicAreaId: int | None = None
    scenicAreaName: str | None = None
    scenicAreaSource: str | None = None
    scenicAreaConfirmed: int | None = None
    userNickname: str | None = None
    age: int | None = None
    gender: str | None = None
    messageType: str = "text"
    voiceText: str | None = None
    userProfile: dict | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    contextJson: dict | None = None
    metadataJson: dict | None = None


class AgentChatVO(BaseModel):
    sessionId: str
    answer: str
    response: str | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    detectedScenicAreaId: int | None = None
    detectedScenicAreaName: str | None = None
    detectionConfidence: float | None = None
    needScenicAreaConfirm: bool = False
    sessionTypeSuggestion: str = "CONSULTATION"
    scenicAreaId: int | None = None
    scenicAreaName: str | None = None


class SessionBindingRequest(BaseModel):
    userId: int
    bindingType: str
    targetId: int
    targetName: str | None = None
    source: str | None = None
    confirmed: int | None = None
    sessionType: str | None = None
    reportDate: str | None = None
    sessionId: str | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    contextJson: dict | None = None
    metadataJson: dict | None = None


class SessionBindingVO(BaseModel):
    agentSessionId: int | None = None
    sessionId: str
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    bindingType: str
    targetId: int
    targetName: str | None = None
    source: str | None = None
    confirmed: int = 1
    sessionType: str = "BOUND_CONTEXT"


class AgentSessionAnalysisVO(BaseModel):
    summary: str | None = None
    overallSentiment: str | None = None
    sentimentScore: Decimal | float | None = None
    focusTopics: list[str] = Field(default_factory=list)
    interestTags: list[str] = Field(default_factory=list)
    serviceSuggestions: list[str] = Field(default_factory=list)
    knowledgeGapPoints: list[str] = Field(default_factory=list)


class SessionAnalysisBatchItemVO(BaseModel):
    sessionId: int | None = None
    sessionCode: str | None = None
    userId: int | None = None
    success: bool | None = None
    skipped: bool | None = None
    message: str | None = None
    summary: str | None = None


class SessionAnalysisBatchVO(BaseModel):
    reportDate: date
    totalCount: int = 0
    successCount: int = 0
    skippedCount: int = 0
    failedCount: int = 0
    items: list[SessionAnalysisBatchItemVO] = Field(default_factory=list)


class SessionAnalysisResultVO(BaseModel):
    code: int = 200
    message: str = "success"
    sessionId: str | None = None
    reportDate: date | str | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    contextVersion: int | None = None
    hasSnapshot: bool = False
    analysis: AgentSessionAnalysisVO | None = None


class SessionAnalysisReportVO(BaseModel):
    id: int
    sessionId: str
    userId: int | None = None
    reportDate: date | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    contextVersion: int | None = None
    hasSnapshot: bool = False
    summary: str | None = None
    overallSentiment: str | None = None
    sentimentScore: Decimal | float | None = None
    focusTopics: list[str] = Field(default_factory=list)
    interestTags: list[str] = Field(default_factory=list)
    serviceSuggestions: list[str] = Field(default_factory=list)
    knowledgeGapPoints: list[str] = Field(default_factory=list)
    analysis: AgentSessionAnalysisVO | None = None
    source: str | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class SessionAnalysisMetricVO(BaseModel):
    label: str
    value: int | float | str | None = None


class SessionAnalysisTrendVO(BaseModel):
    date: date
    count: int = 0
    avgSentimentScore: float | None = None


class SessionAnalysisStatsVO(BaseModel):
    totalCount: int = 0
    userCount: int = 0
    avgSentimentScore: float | None = None
    positiveCount: int = 0
    neutralCount: int = 0
    negativeCount: int = 0
    sentimentDistribution: list[SessionAnalysisMetricVO] = Field(default_factory=list)
    topFocusTopics: list[SessionAnalysisMetricVO] = Field(default_factory=list)
    topInterestTags: list[SessionAnalysisMetricVO] = Field(default_factory=list)
    trend: list[SessionAnalysisTrendVO] = Field(default_factory=list)
