from __future__ import annotations

from datetime import date, date as date_type, datetime, time

from pydantic import BaseModel


class ReservationEnabledSpotVO(BaseModel):
    spotId: int
    scenicAreaId: int
    spotName: str | None = None
    shortIntro: str | None = None
    reservationEnabled: int | None = None
    reservationNotice: str | None = None
    advanceReservationDays: int | None = None
    minAdvanceMinutes: int | None = None


class SpotReservationRuleCreateRequest(BaseModel):
    scenicAreaId: int
    spotId: int
    startTime: time
    endTime: time
    totalCapacity: int
    weekDays: str | None = None
    advanceDays: int | None = None
    remark: str | None = None
    createBy: int | None = None


class SpotReservationRuleUpdateRequest(BaseModel):
    startTime: time | None = None
    endTime: time | None = None
    totalCapacity: int | None = None
    weekDays: str | None = None
    advanceDays: int | None = None
    status: int | None = None
    remark: str | None = None
    updateBy: int | None = None


class SpotReservationRuleStatusRequest(BaseModel):
    status: int
    updateBy: int | None = None


class SpotReservationRuleVO(BaseModel):
    id: int
    scenicAreaId: int
    spotId: int
    spotName: str | None = None
    startTime: time | None = None
    endTime: time | None = None
    totalCapacity: int | None = None
    weekDays: str | None = None
    advanceDays: int | None = None
    status: int | None = None
    remark: str | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class SpotReservationSlotGenerateRequest(BaseModel):
    scenicAreaId: int | None = None
    spotId: int | None = None
    days: int | None = None


class SpotReservationGenerateVO(BaseModel):
    generatedCount: int
    skipCount: int


class SpotReservationSlotCreateRequest(BaseModel):
    scenicAreaId: int
    spotId: int
    visitDate: date
    startTime: time
    endTime: time
    totalCapacity: int
    remark: str | None = None
    createBy: int | None = None


class SpotReservationSlotUpdateRequest(BaseModel):
    totalCapacity: int | None = None
    status: int | None = None
    remark: str | None = None
    updateBy: int | None = None


class SpotReservationSlotVO(BaseModel):
    id: int
    slotId: int
    scenicAreaId: int
    scenicName: str | None = None
    spotId: int
    spotName: str | None = None
    ruleId: int | None = None
    visitDate: date | None = None
    startTime: time | None = None
    endTime: time | None = None
    totalCapacity: int | None = None
    reservedCount: int | None = None
    remainingCount: int | None = None
    available: bool | None = None
    status: int | None = None
    remark: str | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class SpotReservationSlotsQueryVO(BaseModel):
    spotId: int
    spotName: str | None = None
    visitDate: date
    slots: list[SpotReservationSlotVO]


class ReservationVisitorRequest(BaseModel):
    realName: str | None = None
    idCardNo: str | None = None
    booker: bool | None = None


class ReservationVisitorVO(BaseModel):
    realName: str | None = None
    idCardMasked: str | None = None
    booker: bool | None = None
    status: str | None = None


class SpotReservationCreateRequest(BaseModel):
    userId: int
    slotId: int
    visitorCount: int | None = None
    visitors: list[ReservationVisitorRequest] | None = None
    contactName: str | None = None
    contactPhone: str | None = None
    sourceType: str | None = None
    agentSessionCode: str | None = None
    clientRequestId: str | None = None
    remark: str | None = None


class SpotReservationCancelRequest(BaseModel):
    userId: int
    cancelReason: str | None = None


class SpotReservationOrderVO(BaseModel):
    id: int
    reservationNo: str
    userId: int
    nickname: str | None = None
    scenicAreaId: int | None = None
    scenicName: str | None = None
    spotId: int | None = None
    spotName: str | None = None
    slotId: int | None = None
    visitDate: date | None = None
    startTime: time | None = None
    endTime: time | None = None
    visitorCount: int | None = None
    visitors: list[ReservationVisitorVO] = []
    contactName: str | None = None
    contactPhone: str | None = None
    status: str | None = None
    sourceType: str | None = None
    agentSessionCode: str | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    requestContextJson: str | None = None
    clientRequestId: str | None = None
    remark: str | None = None
    cancelReason: str | None = None
    cancelTime: datetime | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class ReservationDashboardScenicAreaOptionVO(BaseModel):
    id: int
    name: str | None = None


class ReservationDashboardSummaryVO(BaseModel):
    orderCount: int = 0
    orderCompareText: str | None = None
    visitorCount: int = 0
    visitorHint: str | None = None
    capacityUsageRate: float = 0
    capacityHint: str | None = None
    cancelRate: float = 0
    cancelHint: str | None = None


class ReservationDashboardCapacitySpotVO(BaseModel):
    spotId: int
    spotName: str | None = None
    totalCapacity: int = 0
    reservedCount: int = 0
    remainingCount: int = 0
    usageRate: float = 0


class ReservationDashboardSourceDistributionVO(BaseModel):
    sourceType: str | None = None
    sourceName: str | None = None
    rate: float = 0
    orderCount: int = 0


class ReservationDashboardHeatSpotVO(BaseModel):
    spotId: int
    spotName: str | None = None
    x: float | None = None
    y: float | None = None
    level: str | None = None
    totalCapacity: int = 0
    reservedCount: int = 0
    remainingCount: int = 0
    usageRate: float = 0


class ReservationDashboardTrendVO(BaseModel):
    date: date_type | None = None
    label: str | None = None
    orderCount: int = 0
    visitorCount: int = 0


class ReservationDashboardStatusDistributionVO(BaseModel):
    status: str | None = None
    statusName: str | None = None
    rate: float = 0
    color: str | None = None
    orderCount: int = 0


class ReservationDashboardPeakTimeVO(BaseModel):
    startTime: time | None = None
    endTime: time | None = None
    timeRange: str | None = None
    visitorCount: int = 0
    note: str | None = None
    level: str | None = None


class ReservationDashboardHotSpotRankVO(BaseModel):
    spotId: int
    spotName: str | None = None
    orderCount: int = 0
    usageRate: float = 0
    remainingCount: int = 0
    level: str | None = None
    note: str | None = None


class ReservationDashboardWarningVO(BaseModel):
    title: str
    level: str | None = None
    tag: str | None = None
    description: str | None = None


class ReservationDashboardLiveActivityVO(BaseModel):
    title: str
    timeText: str | None = None
    description: str | None = None


class ReservationDashboardVO(BaseModel):
    scenicAreas: list[ReservationDashboardScenicAreaOptionVO] = []
    summary: ReservationDashboardSummaryVO
    capacityRanks: list[ReservationDashboardCapacitySpotVO] = []
    sourceDistribution: list[ReservationDashboardSourceDistributionVO] = []
    heatSpots: list[ReservationDashboardHeatSpotVO] = []
    trend: list[ReservationDashboardTrendVO] = []
    statusDistribution: list[ReservationDashboardStatusDistributionVO] = []
    peakTimes: list[ReservationDashboardPeakTimeVO] = []
    hotSpotRanks: list[ReservationDashboardHotSpotRankVO] = []
    warnings: list[ReservationDashboardWarningVO] = []
    liveActivities: list[ReservationDashboardLiveActivityVO] = []
