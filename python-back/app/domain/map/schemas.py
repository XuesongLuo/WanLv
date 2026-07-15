from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class ScenicAreaCreateRequest(BaseModel):
    scenicName: str
    scenicCode: str | None = None
    province: str | None = None
    city: str | None = None
    district: str | None = None
    address: str | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    description: str | None = None
    openingHours: str | None = None
    contactPhone: str | None = None
    coverImageUrl: str | None = None
    mapBaseImageUrl: str | None = None
    mapCenterLng: Decimal | None = None
    mapCenterLat: Decimal | None = None
    defaultZoom: Decimal | None = None
    minZoom: Decimal | None = None
    maxZoom: Decimal | None = None
    mapBoundsJson: str | None = None
    createBy: int | None = None
    updateBy: int | None = None
    status: int | None = None


class ScenicAreaUpdateRequest(BaseModel):
    id: int
    scenicName: str | None = None
    scenicCode: str | None = None
    province: str | None = None
    city: str | None = None
    district: str | None = None
    address: str | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    description: str | None = None
    openingHours: str | None = None
    contactPhone: str | None = None
    coverImageUrl: str | None = None
    mapBaseImageUrl: str | None = None
    mapCenterLng: Decimal | None = None
    mapCenterLat: Decimal | None = None
    defaultZoom: Decimal | None = None
    minZoom: Decimal | None = None
    maxZoom: Decimal | None = None
    mapBoundsJson: str | None = None
    updateBy: int | None = None
    status: int | None = None


class ScenicSpotCreateRequest(BaseModel):
    scenicAreaId: int
    spotName: str
    poiType: str | None = None
    iconType: str | None = None
    spotCode: str | None = None
    shortIntro: str | None = None
    description: str | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    stayDurationMinutes: int | None = None
    openingHours: str | None = None
    coverImageUrl: str | None = None
    audioUrl: str | None = None
    videoUrl: str | None = None
    knowledgeDocId: int | None = None
    recommendedLevel: int | None = None
    createBy: int | None = None
    updateBy: int | None = None
    sortNo: int | None = None
    status: int | None = None
    reservationEnabled: int | None = None
    reservationNotice: str | None = None
    advanceReservationDays: int | None = None
    minAdvanceMinutes: int | None = None


class ScenicSpotUpdateRequest(BaseModel):
    id: int
    scenicAreaId: int | None = None
    spotName: str | None = None
    poiType: str | None = None
    iconType: str | None = None
    spotCode: str | None = None
    shortIntro: str | None = None
    description: str | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    stayDurationMinutes: int | None = None
    openingHours: str | None = None
    coverImageUrl: str | None = None
    audioUrl: str | None = None
    videoUrl: str | None = None
    knowledgeDocId: int | None = None
    recommendedLevel: int | None = None
    updateBy: int | None = None
    sortNo: int | None = None
    status: int | None = None
    reservationEnabled: int | None = None
    reservationNotice: str | None = None
    advanceReservationDays: int | None = None
    minAdvanceMinutes: int | None = None


class ScenicGeoFeatureCreateRequest(BaseModel):
    scenicAreaId: int
    featureName: str
    featureType: str
    geometryType: str | None = None
    featureSubType: str | None = None
    lengthMeters: int | None = None
    propertiesJson: str | None = None
    geojson: str
    status: int | None = None
    deleted: int | None = None


class ScenicGeoFeatureUpdateRequest(BaseModel):
    id: int
    scenicAreaId: int | None = None
    featureName: str | None = None
    featureType: str | None = None
    geometryType: str | None = None
    featureSubType: str | None = None
    lengthMeters: int | None = None
    propertiesJson: str | None = None
    geojson: str | None = None
    status: int | None = None
    deleted: int | None = None


class ScenicAreaVO(BaseModel):
    id: int
    scenicName: str | None = None
    scenicCode: str | None = None
    province: str | None = None
    city: str | None = None
    district: str | None = None
    address: str | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    description: str | None = None
    openingHours: str | None = None
    contactPhone: str | None = None
    coverImageUrl: str | None = None
    mapBaseImageUrl: str | None = None
    mapCenterLng: Decimal | None = None
    mapCenterLat: Decimal | None = None
    defaultZoom: Decimal | None = None
    minZoom: Decimal | None = None
    maxZoom: Decimal | None = None
    mapBoundsJson: str | None = None
    status: int | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class ScenicSpotVO(BaseModel):
    id: int
    scenicAreaId: int
    spotName: str | None = None
    poiType: str | None = None
    iconType: str | None = None
    spotCode: str | None = None
    shortIntro: str | None = None
    description: str | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    stayDurationMinutes: int | None = None
    openingHours: str | None = None
    coverImageUrl: str | None = None
    audioUrl: str | None = None
    videoUrl: str | None = None
    knowledgeDocId: int | None = None
    recommendedLevel: int | None = None
    sortNo: int | None = None
    status: int | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None
    reservationEnabled: int | None = None
    reservationNotice: str | None = None
    advanceReservationDays: int | None = None
    minAdvanceMinutes: int | None = None


class ScenicGeoFeatureVO(BaseModel):
    id: int
    scenicAreaId: int
    featureName: str | None = None
    featureType: str | None = None
    geometryType: str | None = None
    featureSubType: str | None = None
    lengthMeters: int | None = None
    propertiesJson: str | None = None
    geojson: str | None = None
    status: int | None = None
    deleted: int | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class MapRouteVO(BaseModel):
    id: int
    scenicAreaId: int
    routeName: str | None = None
    routeType: str | None = None
    suitableCrowd: str | None = None
    durationMinutes: int | None = None
    distanceMeters: int | None = None
    description: str | None = None
    recommendedReason: str | None = None
    geojson: str | None = None
    geoVersion: int | None = None


class TourRouteSpotRequest(BaseModel):
    spotId: int
    sortNo: int | None = None
    stayDurationMinutes: int | None = None
    isMustVisit: int | None = None
    remark: str | None = None


class TourRouteCreateRequest(BaseModel):
    scenicAreaId: int
    routeName: str
    routeType: str | None = None
    suitableCrowd: str | None = None
    durationMinutes: int | None = None
    distanceMeters: int | None = None
    description: str | None = None
    recommendedReason: str | None = None
    status: int | None = None
    routeSpots: list[TourRouteSpotRequest] | None = None


class TourRouteUpdateRequest(BaseModel):
    id: int
    scenicAreaId: int | None = None
    routeName: str | None = None
    routeType: str | None = None
    suitableCrowd: str | None = None
    durationMinutes: int | None = None
    distanceMeters: int | None = None
    description: str | None = None
    recommendedReason: str | None = None
    status: int | None = None
    routeSpots: list[TourRouteSpotRequest] | None = None


class TourRouteVO(BaseModel):
    id: int
    scenicAreaId: int
    routeName: str | None = None
    routeType: str | None = None
    suitableCrowd: str | None = None
    durationMinutes: int | None = None
    distanceMeters: int | None = None
    description: str | None = None
    recommendedReason: str | None = None
    status: int | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class TourRouteGeoVO(BaseModel):
    id: int
    routeId: int
    scenicAreaId: int | None = None
    geojson: str | None = None
    version: int | None = None
    status: int | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class TourRouteGeoCreateRequest(BaseModel):
    routeId: int
    scenicAreaId: int | None = None
    geojson: str
    version: int | None = None
    status: int | None = None


class TourRouteGeoUpdateRequest(BaseModel):
    id: int
    routeId: int | None = None
    scenicAreaId: int | None = None
    geojson: str | None = None
    version: int | None = None
    status: int | None = None


class RouteGeoGenerateRequest(BaseModel):
    roadTypes: list[str] | None = None
    snapToleranceMeters: float | None = None
    saveAsVersion: bool | None = None
    version: int | None = None
    status: int | None = None
    overwriteActive: bool | None = None
    fallbackStrategy: str | None = None


class AgentRouteGeoGenerateRequest(BaseModel):
    userId: int
    scenicName: str
    spotNames: list[str]
    routeName: str | None = None
    roadTypes: list[str] | None = None
    snapToleranceMeters: float | None = None
    fallbackStrategy: str | None = None


class RouteSpotDetailVO(BaseModel):
    relationId: int | None = None
    routeId: int | None = None
    spotId: int | None = None
    sortNo: int | None = None
    stayDurationMinutes: int | None = None
    isMustVisit: int | None = None
    remark: str | None = None
    spotName: str | None = None
    poiType: str | None = None
    iconType: str | None = None
    spotCode: str | None = None
    shortIntro: str | None = None
    description: str | None = None
    coverImageUrl: str | None = None
    audioUrl: str | None = None
    videoUrl: str | None = None
    knowledgeDocId: int | None = None
    recommendedLevel: int | None = None
    longitude: Decimal | None = None
    latitude: Decimal | None = None


class RouteDetailVO(BaseModel):
    route: TourRouteVO
    routeGeo: TourRouteGeoVO | None = None
    spots: list[RouteSpotDetailVO]


class RouteGeoGenerateWarningVO(BaseModel):
    code: str | None = None
    message: str | None = None


class RouteGeoGenerateVO(BaseModel):
    routeId: int
    scenicAreaId: int
    routeName: str | None = None
    version: int | None = None
    saved: bool | None = None
    routeGeoId: int | None = None
    distanceMeters: float | None = None
    spotCount: int | None = None
    roadSegmentCount: int | None = None
    geojson: dict | None = None
    spots: list[RouteSpotDetailVO]
    warnings: list[RouteGeoGenerateWarningVO]


class AgentRouteGeoVO(BaseModel):
    id: int
    userId: int
    scenicAreaId: int
    routeName: str | None = None
    agentSessionCode: str | None = None
    tenantId: str | None = None
    appCode: str | None = None
    assistantCode: str | None = None
    channel: str | None = None
    endUserId: str | None = None
    requestContextJson: str | None = None
    geojson: str | None = None
    spotIdsJson: str | None = None
    spotNamesJson: str | None = None
    distanceMeters: Decimal | None = None
    spotCount: int | None = None
    roadSegmentCount: int | None = None
    createTime: datetime | None = None
    updateTime: datetime | None = None


class MapInteractionLogCreateRequest(BaseModel):
    userId: int | None = None
    sessionId: str | None = None
    scenicAreaId: int
    spotId: int | None = None
    routeId: int | None = None
    actionType: str
    actionSource: str | None = None
    agentResultJson: str | None = None
    remark: str | None = None


class MapInitVO(BaseModel):
    scenicArea: ScenicAreaVO
    geoFeatures: list[ScenicGeoFeatureVO]
    spots: list[ScenicSpotVO]
    routes: list[MapRouteVO]
