from __future__ import annotations

import heapq
import json
from dataclasses import dataclass
from datetime import datetime
from math import asin, cos, radians, sin, sqrt
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.domain.map.schemas import (
    AgentRouteGeoGenerateRequest,
    AgentRouteGeoVO,
    MapInitVO,
    MapInteractionLogCreateRequest,
    MapRouteVO,
    RouteDetailVO,
    RouteGeoGenerateRequest,
    RouteGeoGenerateVO,
    RouteGeoGenerateWarningVO,
    RouteSpotDetailVO,
    ScenicAreaCreateRequest,
    ScenicAreaUpdateRequest,
    ScenicAreaVO,
    ScenicGeoFeatureCreateRequest,
    ScenicGeoFeatureUpdateRequest,
    ScenicGeoFeatureVO,
    ScenicSpotCreateRequest,
    ScenicSpotUpdateRequest,
    ScenicSpotVO,
    TourRouteCreateRequest,
    TourRouteGeoCreateRequest,
    TourRouteGeoUpdateRequest,
    TourRouteSpotRequest,
    TourRouteUpdateRequest,
    TourRouteVO,
    TourRouteGeoVO,
)
from app.domain.user.schemas import PageResultVO
from app.repositories.map_repository import MapRepository

FEATURE_TYPE_ROAD = "ROAD"
DEFAULT_SNAP_TOLERANCE_METERS = 80.0
NODE_MERGE_TOLERANCE_METERS = 3.0
FALLBACK_DIRECT_SEGMENT = "DIRECT_SEGMENT"
FALLBACK_FAIL = "FAIL"


@dataclass(frozen=True)
class GeoPoint:
    lng: float
    lat: float


@dataclass(frozen=True)
class RoadSegment:
    from_point: GeoPoint
    to_point: GeoPoint
    from_node_id: int
    to_node_id: int


@dataclass(frozen=True)
class ProjectionResult:
    segment: RoadSegment
    projected_point: GeoPoint
    distance_meters: float


@dataclass(frozen=True)
class SnappedSpot:
    spot: RouteSpotDetailVO
    node_id: int
    point: GeoPoint
    distance_meters: float


class RoadNetwork:
    def __init__(self) -> None:
        self.nodes: list[GeoPoint] = []
        self.adjacency: dict[int, list[tuple[int, float]]] = {}
        self.segments: list[RoadSegment] = []

    def find_or_create_node(self, point: GeoPoint, distance_fn) -> int:
        for index, node in enumerate(self.nodes):
            if distance_fn(node, point) <= NODE_MERGE_TOLERANCE_METERS:
                return index
        node_id = len(self.nodes)
        self.nodes.append(point)
        return node_id

    def add_edge(self, from_node_id: int, to_node_id: int, distance_fn) -> None:
        if from_node_id == to_node_id:
            return
        weight = distance_fn(self.nodes[from_node_id], self.nodes[to_node_id])
        self.adjacency.setdefault(from_node_id, []).append((to_node_id, weight))
        self.adjacency.setdefault(to_node_id, []).append((from_node_id, weight))


class MapService:
    def __init__(self, session: Session) -> None:
        self.repository = MapRepository(session)

    def page_scenic_areas(
        self,
        page_num: int,
        page_size: int,
        scenic_name: str | None,
        status: int | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_scenic_areas(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_name=scenic_name.strip() if scenic_name and scenic_name.strip() else None,
            status=status,
        )
        return PageResultVO(
            total=total,
            records=[self._build_scenic_area_vo(row).model_dump() for row in rows],
        )

    def get_scenic_area_by_id(self, scenic_area_id: int) -> ScenicAreaVO:
        area = self.repository.get_scenic_area_by_id(scenic_area_id)
        if not area:
            raise AppException("Scenic area does not exist")
        return self._build_scenic_area_vo(area)

    def create_scenic_area(self, payload: ScenicAreaCreateRequest) -> ScenicAreaVO:
        if not payload.scenicName or not payload.scenicName.strip():
            raise AppException("scenicName is required")
        now = datetime.now()
        scenic_area_id = self.repository.insert_scenic_area(
            {
                "scenic_name": payload.scenicName.strip(),
                "scenic_code": self._clean_text(payload.scenicCode),
                "province": self._clean_text(payload.province),
                "city": self._clean_text(payload.city),
                "district": self._clean_text(payload.district),
                "address": self._clean_text(payload.address),
                "longitude": payload.longitude,
                "latitude": payload.latitude,
                "description": self._clean_text(payload.description),
                "opening_hours": self._clean_text(payload.openingHours),
                "contact_phone": self._clean_text(payload.contactPhone),
                "cover_image_url": self._clean_text(payload.coverImageUrl),
                "map_base_image_url": self._clean_text(payload.mapBaseImageUrl),
                "map_center_lng": payload.mapCenterLng,
                "map_center_lat": payload.mapCenterLat,
                "default_zoom": payload.defaultZoom,
                "min_zoom": payload.minZoom,
                "max_zoom": payload.maxZoom,
                "map_bounds_json": self._clean_text(payload.mapBoundsJson),
                "status": 1 if payload.status is None else payload.status,
                "deleted": 0,
                "create_by": payload.createBy,
                "create_time": now,
                "update_by": payload.updateBy,
                "update_time": now,
            }
        )
        return self.get_scenic_area_by_id(scenic_area_id)

    def update_scenic_area(self, payload: ScenicAreaUpdateRequest) -> ScenicAreaVO:
        self.get_scenic_area_by_id(payload.id)
        updates: dict[str, Any] = {}
        self._put_text_if_present(updates, "scenic_name", payload.scenicName)
        self._put_text_if_present(updates, "scenic_code", payload.scenicCode)
        self._put_nullable(updates, "province", payload.province)
        self._put_nullable(updates, "city", payload.city)
        self._put_nullable(updates, "district", payload.district)
        self._put_nullable(updates, "address", payload.address)
        self._put_nullable(updates, "longitude", payload.longitude)
        self._put_nullable(updates, "latitude", payload.latitude)
        self._put_nullable(updates, "description", payload.description)
        self._put_nullable(updates, "opening_hours", payload.openingHours)
        self._put_nullable(updates, "contact_phone", payload.contactPhone)
        self._put_nullable(updates, "cover_image_url", payload.coverImageUrl)
        self._put_nullable(updates, "map_base_image_url", payload.mapBaseImageUrl)
        self._put_nullable(updates, "map_center_lng", payload.mapCenterLng)
        self._put_nullable(updates, "map_center_lat", payload.mapCenterLat)
        self._put_nullable(updates, "default_zoom", payload.defaultZoom)
        self._put_nullable(updates, "min_zoom", payload.minZoom)
        self._put_nullable(updates, "max_zoom", payload.maxZoom)
        self._put_nullable(updates, "map_bounds_json", payload.mapBoundsJson)
        self._put_nullable(updates, "update_by", payload.updateBy)
        if payload.status is not None:
            updates["status"] = payload.status
        if not updates:
            raise AppException("No scenic area updates provided")
        self.repository.update_scenic_area(payload.id, updates)
        return self.get_scenic_area_by_id(payload.id)

    def delete_scenic_area(self, scenic_area_id: int) -> None:
        self.get_scenic_area_by_id(scenic_area_id)
        self.repository.disable_route_geos_by_scenic_area(scenic_area_id)
        self.repository.logical_delete_routes_by_scenic_area(scenic_area_id)
        self.repository.logical_delete_spots_by_scenic_area(scenic_area_id)
        self.repository.logical_delete_geo_features_by_scenic_area(scenic_area_id)
        self.repository.logical_delete_scenic_area(scenic_area_id)

    def page_spots(
        self,
        page_num: int,
        page_size: int,
        scenic_area_id: int | None,
        spot_name: str | None,
        status: int | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_spots(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_area_id=scenic_area_id,
            spot_name=spot_name.strip() if spot_name and spot_name.strip() else None,
            status=status,
        )
        return PageResultVO(
            total=total,
            records=[self._build_spot_vo(row).model_dump() for row in rows],
        )

    def get_spot_detail(self, spot_id: int) -> ScenicSpotVO:
        spot = self.repository.get_spot_by_id(spot_id, active_only=True)
        if not spot:
            raise AppException("Spot does not exist or is inactive")
        return self._build_spot_vo(spot)

    def create_spot(self, payload: ScenicSpotCreateRequest) -> ScenicSpotVO:
        if payload.scenicAreaId <= 0:
            raise AppException("scenicAreaId is required")
        if not payload.spotName or not payload.spotName.strip():
            raise AppException("spotName is required")
        self.get_scenic_area_by_id(payload.scenicAreaId)
        now = datetime.now()
        spot_id = self.repository.insert_spot(
            {
                "scenic_area_id": payload.scenicAreaId,
                "spot_name": payload.spotName.strip(),
                "poi_type": self._clean_text(payload.poiType) or "SCENIC_SPOT",
                "icon_type": self._clean_text(payload.iconType),
                "spot_code": self._clean_text(payload.spotCode),
                "short_intro": self._clean_text(payload.shortIntro),
                "description": self._clean_text(payload.description),
                "longitude": payload.longitude,
                "latitude": payload.latitude,
                "stay_duration_minutes": payload.stayDurationMinutes,
                "opening_hours": self._clean_text(payload.openingHours),
                "cover_image_url": self._clean_text(payload.coverImageUrl),
                "audio_url": self._clean_text(payload.audioUrl),
                "video_url": self._clean_text(payload.videoUrl),
                "knowledge_doc_id": payload.knowledgeDocId,
                "recommended_level": 0 if payload.recommendedLevel is None else payload.recommendedLevel,
                "sort_no": 0 if payload.sortNo is None else payload.sortNo,
                "status": 1 if payload.status is None else payload.status,
                "reservation_enabled": 0 if payload.reservationEnabled is None else payload.reservationEnabled,
                "reservation_notice": self._clean_text(payload.reservationNotice),
                "advance_reservation_days": 7 if payload.advanceReservationDays is None else payload.advanceReservationDays,
                "min_advance_minutes": 30 if payload.minAdvanceMinutes is None else payload.minAdvanceMinutes,
                "deleted": 0,
                "create_by": payload.createBy,
                "create_time": now,
                "update_by": payload.updateBy,
                "update_time": now,
            }
        )
        created = self.repository.get_spot_by_id(spot_id)
        return self._build_spot_vo(created)

    def update_spot(self, payload: ScenicSpotUpdateRequest) -> ScenicSpotVO:
        existing = self.repository.get_spot_by_id(payload.id)
        if not existing:
            raise AppException("Spot does not exist")
        if payload.scenicAreaId is not None:
            self.get_scenic_area_by_id(payload.scenicAreaId)
        updates: dict[str, Any] = {}
        self._put_nullable(updates, "scenic_area_id", payload.scenicAreaId)
        self._put_text_if_present(updates, "spot_name", payload.spotName)
        self._put_nullable(updates, "poi_type", payload.poiType)
        self._put_nullable(updates, "icon_type", payload.iconType)
        self._put_nullable(updates, "spot_code", payload.spotCode)
        self._put_nullable(updates, "short_intro", payload.shortIntro)
        self._put_nullable(updates, "description", payload.description)
        self._put_nullable(updates, "longitude", payload.longitude)
        self._put_nullable(updates, "latitude", payload.latitude)
        self._put_nullable(updates, "stay_duration_minutes", payload.stayDurationMinutes)
        self._put_nullable(updates, "opening_hours", payload.openingHours)
        self._put_nullable(updates, "cover_image_url", payload.coverImageUrl)
        self._put_nullable(updates, "audio_url", payload.audioUrl)
        self._put_nullable(updates, "video_url", payload.videoUrl)
        self._put_nullable(updates, "knowledge_doc_id", payload.knowledgeDocId)
        self._put_nullable(updates, "recommended_level", payload.recommendedLevel)
        self._put_nullable(updates, "sort_no", payload.sortNo)
        self._put_nullable(updates, "reservation_enabled", payload.reservationEnabled)
        self._put_nullable(updates, "reservation_notice", payload.reservationNotice)
        self._put_nullable(updates, "advance_reservation_days", payload.advanceReservationDays)
        self._put_nullable(updates, "min_advance_minutes", payload.minAdvanceMinutes)
        self._put_nullable(updates, "update_by", payload.updateBy)
        if payload.status is not None:
            updates["status"] = payload.status
        if not updates:
            raise AppException("No spot updates provided")
        self.repository.update_spot(payload.id, updates)
        updated = self.repository.get_spot_by_id(payload.id)
        return self._build_spot_vo(updated)

    def delete_spot(self, spot_id: int) -> None:
        existing = self.repository.get_spot_by_id(spot_id)
        if not existing:
            raise AppException("Spot does not exist")
        for route_id in self.repository.list_route_ids_by_spot_id(spot_id):
            self.repository.disable_route_geos_by_route_id(route_id)
            self.repository.delete_route_spot_relations(route_id)
            self.repository.logical_delete_route(route_id)
        self.repository.logical_delete_spot(spot_id)

    def get_map_init_data(self, scenic_area_id: int) -> MapInitVO:
        scenic_area = self.repository.get_scenic_area_by_id(scenic_area_id, active_only=True)
        if not scenic_area:
            raise AppException("Scenic area does not exist or is inactive")
        return MapInitVO(
            scenicArea=self._build_scenic_area_vo(scenic_area),
            geoFeatures=[
                self._build_geo_feature_vo(row)
                for row in self.repository.list_active_geo_features_by_scenic_area_id(scenic_area_id)
            ],
            spots=[
                self._build_spot_vo(row)
                for row in self.repository.list_active_spots_by_scenic_area_id(scenic_area_id)
            ],
            routes=[
                self._build_map_route_vo(row)
                for row in self.repository.list_map_routes_by_scenic_area_id(scenic_area_id)
            ],
        )

    def page_routes(
        self,
        page_num: int,
        page_size: int,
        scenic_area_id: int | None,
        route_name: str | None,
        status: int | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_routes(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_area_id=scenic_area_id,
            route_name=route_name.strip() if route_name and route_name.strip() else None,
            status=status,
        )
        return PageResultVO(
            total=total,
            records=[self._build_route_vo(row).model_dump() for row in rows],
        )

    def get_route_detail(self, route_id: int) -> RouteDetailVO:
        route = self.repository.get_route_by_id(route_id, active_only=True)
        if not route:
            raise AppException("Route does not exist or is inactive")
        route_geo = self.repository.get_latest_active_route_geo_by_route_id(route_id)
        return RouteDetailVO(
            route=self._build_route_vo(route),
            routeGeo=self._build_route_geo_vo(route_geo) if route_geo else None,
            spots=[self._build_route_spot_detail_vo(row) for row in self.repository.list_route_spot_details(route_id)],
        )

    def create_route(self, payload: TourRouteCreateRequest) -> TourRouteVO:
        if payload.scenicAreaId <= 0:
            raise AppException("scenicAreaId is required")
        if not payload.routeName or not payload.routeName.strip():
            raise AppException("routeName is required")
        self.get_scenic_area_by_id(payload.scenicAreaId)
        now = datetime.now()
        route_id = self.repository.insert_route(
            {
                "scenic_area_id": payload.scenicAreaId,
                "route_name": payload.routeName.strip(),
                "route_type": self._clean_text(payload.routeType),
                "suitable_crowd": self._clean_text(payload.suitableCrowd),
                "duration_minutes": payload.durationMinutes,
                "distance_meters": payload.distanceMeters,
                "description": self._clean_text(payload.description),
                "recommended_reason": self._clean_text(payload.recommendedReason),
                "status": 1 if payload.status is None else payload.status,
                "deleted": 0,
                "create_by": None,
                "create_time": now,
                "update_by": None,
                "update_time": now,
            }
        )
        self._replace_route_spots(route_id, payload.scenicAreaId, payload.routeSpots)
        route = self.repository.get_route_by_id(route_id)
        return self._build_route_vo(route)

    def update_route(self, payload: TourRouteUpdateRequest) -> TourRouteVO:
        existing = self.repository.get_route_by_id(payload.id)
        if not existing:
            raise AppException("Route does not exist")
        scenic_area_id = payload.scenicAreaId if payload.scenicAreaId is not None else int(existing["scenic_area_id"])
        self.get_scenic_area_by_id(scenic_area_id)
        updates: dict[str, Any] = {}
        self._put_nullable(updates, "scenic_area_id", payload.scenicAreaId)
        self._put_text_if_present(updates, "route_name", payload.routeName)
        self._put_nullable(updates, "route_type", payload.routeType)
        self._put_nullable(updates, "suitable_crowd", payload.suitableCrowd)
        self._put_nullable(updates, "duration_minutes", payload.durationMinutes)
        self._put_nullable(updates, "distance_meters", payload.distanceMeters)
        self._put_nullable(updates, "description", payload.description)
        self._put_nullable(updates, "recommended_reason", payload.recommendedReason)
        if payload.status is not None:
            updates["status"] = payload.status
        if updates:
            self.repository.update_route(payload.id, updates)
        if payload.routeSpots is not None:
            self._replace_route_spots(payload.id, scenic_area_id, payload.routeSpots)
        route = self.repository.get_route_by_id(payload.id)
        return self._build_route_vo(route)

    def delete_route(self, route_id: int) -> None:
        existing = self.repository.get_route_by_id(route_id)
        if not existing:
            raise AppException("Route does not exist")
        self.repository.disable_route_geos_by_route_id(route_id)
        self.repository.delete_route_spot_relations(route_id)
        self.repository.logical_delete_route(route_id)

    def list_geo_features(self, scenic_area_id: int) -> list[ScenicGeoFeatureVO]:
        scenic_area = self.repository.get_scenic_area_by_id(scenic_area_id)
        if not scenic_area:
            raise AppException("Scenic area does not exist")
        return [self._build_geo_feature_vo(row) for row in self.repository.list_geo_features(scenic_area_id)]

    def create_geo_feature(self, payload: ScenicGeoFeatureCreateRequest) -> ScenicGeoFeatureVO:
        if payload.scenicAreaId <= 0:
            raise AppException("scenicAreaId is required")
        if not payload.featureName or not payload.featureName.strip():
            raise AppException("featureName is required")
        if not payload.featureType or not payload.featureType.strip():
            raise AppException("featureType is required")
        if not payload.geojson or not payload.geojson.strip():
            raise AppException("geojson is required")
        self.get_scenic_area_by_id(payload.scenicAreaId)
        now = datetime.now()
        feature_id = self.repository.insert_geo_feature(
            {
                "scenic_area_id": payload.scenicAreaId,
                "feature_name": payload.featureName.strip(),
                "feature_type": payload.featureType.strip(),
                "geometry_type": self._clean_text(payload.geometryType),
                "feature_sub_type": self._clean_text(payload.featureSubType),
                "length_meters": payload.lengthMeters,
                "properties_json": self._clean_text(payload.propertiesJson),
                "geojson": payload.geojson.strip(),
                "status": 1 if payload.status is None else payload.status,
                "deleted": 0 if payload.deleted is None else payload.deleted,
                "create_time": now,
                "update_time": now,
            }
        )
        created = self.repository.get_geo_feature_by_id(feature_id)
        return self._build_geo_feature_vo(created)

    def update_geo_feature(self, payload: ScenicGeoFeatureUpdateRequest) -> ScenicGeoFeatureVO:
        existing = self.repository.get_geo_feature_by_id(payload.id)
        if not existing:
            raise AppException("Geo feature does not exist")
        if payload.scenicAreaId is not None:
            self.get_scenic_area_by_id(payload.scenicAreaId)
        updates: dict[str, Any] = {}
        self._put_nullable(updates, "scenic_area_id", payload.scenicAreaId)
        self._put_text_if_present(updates, "feature_name", payload.featureName)
        self._put_text_if_present(updates, "feature_type", payload.featureType)
        self._put_nullable(updates, "geometry_type", payload.geometryType)
        self._put_nullable(updates, "feature_sub_type", payload.featureSubType)
        self._put_nullable(updates, "length_meters", payload.lengthMeters)
        self._put_nullable(updates, "properties_json", payload.propertiesJson)
        if payload.geojson is not None and payload.geojson.strip():
            updates["geojson"] = payload.geojson.strip()
        if payload.status is not None:
            updates["status"] = payload.status
        if payload.deleted is not None:
            updates["deleted"] = payload.deleted
        if not updates:
            raise AppException("No geo feature updates provided")
        self.repository.update_geo_feature(payload.id, updates)
        updated = self.repository.get_geo_feature_by_id(payload.id)
        if not updated:
            raise AppException("Geo feature does not exist")
        return self._build_geo_feature_vo(updated)

    def delete_geo_feature(self, feature_id: int) -> None:
        existing = self.repository.get_geo_feature_by_id(feature_id)
        if not existing:
            raise AppException("Geo feature does not exist")
        self.repository.logical_delete_geo_feature(feature_id)

    def list_route_geos(self, route_id: int) -> list[TourRouteGeoVO]:
        return [self._build_route_geo_vo(row) for row in self.repository.list_route_geos(route_id)]

    def create_route_geo(self, payload: TourRouteGeoCreateRequest) -> TourRouteGeoVO:
        route = self.repository.get_route_by_id(payload.routeId)
        if not route:
            raise AppException("Route does not exist")
        if not payload.geojson or not payload.geojson.strip():
            raise AppException("geojson is required")
        scenic_area_id = int(route["scenic_area_id"])
        now = datetime.now()
        route_geo_id = self.repository.insert_route_geo(
            {
                "route_id": payload.routeId,
                "scenic_area_id": scenic_area_id,
                "geojson": payload.geojson.strip(),
                "version": payload.version if payload.version is not None else self._get_next_route_geo_version(payload.routeId),
                "status": 1 if payload.status is None else payload.status,
                "create_time": now,
                "update_time": now,
            }
        )
        route_geo = self.repository.get_route_geo_by_id(route_geo_id)
        return self._build_route_geo_vo(route_geo)

    def update_route_geo(self, payload: TourRouteGeoUpdateRequest) -> TourRouteGeoVO:
        route_geo = self.repository.get_route_geo_by_id(payload.id)
        if not route_geo:
            raise AppException("Route geo does not exist")
        updates: dict[str, Any] = {}
        self._put_nullable(updates, "route_id", payload.routeId)
        self._put_nullable(updates, "scenic_area_id", payload.scenicAreaId)
        if payload.geojson is not None and payload.geojson.strip():
            updates["geojson"] = payload.geojson.strip()
        self._put_nullable(updates, "version", payload.version)
        self._put_nullable(updates, "status", payload.status)
        if not updates:
            raise AppException("No route geo updates provided")
        self.repository.update_route_geo(payload.id, updates)
        updated = self.repository.get_route_geo_by_id(payload.id)
        return self._build_route_geo_vo(updated)

    def generate_route_geo(self, route_id: int, payload: RouteGeoGenerateRequest | None) -> RouteGeoGenerateVO:
        route = self.repository.get_route_by_id(route_id)
        if not route:
            raise AppException("Route does not exist")
        spots = [self._build_route_spot_detail_vo(row) for row in self.repository.list_route_spot_details(route_id)]
        if len(spots) < 2:
            raise AppException("At least 2 valid spots are required to generate route geo")
        request = payload or RouteGeoGenerateRequest()
        self._validate_route_spot_coordinates(spots)
        snap_tolerance_meters = (
            DEFAULT_SNAP_TOLERANCE_METERS
            if request.snapToleranceMeters is None
            else request.snapToleranceMeters
        )
        if snap_tolerance_meters < 0:
            raise AppException("snapToleranceMeters cannot be negative")
        fallback_strategy = self._normalize_fallback_strategy(request.fallbackStrategy)
        road_types = self._normalize_road_types(request.roadTypes)
        warnings: list[RouteGeoGenerateWarningVO] = []
        road_network = self._build_road_network(int(route["scenic_area_id"]), road_types, warnings)
        if not road_network.segments:
            raise AppException("Current scenic area has no usable road geometry")

        snapped_spots: list[SnappedSpot] = []
        for spot in spots:
            snapped_spot = self._snap_spot_to_road(spot, road_network)
            if snapped_spot.distance_meters > snap_tolerance_meters:
                if fallback_strategy == FALLBACK_FAIL:
                    raise AppException("Spot cannot be snapped to road and fallbackStrategy is FAIL")
                warnings.append(
                    RouteGeoGenerateWarningVO(
                        code="SPOT_SNAP_DISTANCE_EXCEEDED",
                        message=(
                            f"Spot {spot.spotName or spot.spotId} is {snapped_spot.distance_meters:.1f}m from nearest road, "
                            f"exceeding suggested tolerance {snap_tolerance_meters:.1f}m"
                        ),
                    )
                )
            snapped_spots.append(snapped_spot)

        coordinates, road_segment_count = self._build_route_path(snapped_spots, road_network, fallback_strategy, warnings)
        if len(coordinates) < 2:
            raise AppException("Route needs at least 2 distinct path points to build geojson")
        total_distance = self._calculate_line_distance(coordinates)
        geojson = {
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": [[round(point.lng, 6), round(point.lat, 6)] for point in coordinates],
            },
            "properties": {
                "routeId": route_id,
                "scenicAreaId": int(route["scenic_area_id"]),
                "routeName": route.get("route_name"),
                "generated": True,
                "algorithm": "road-network-shortest-path",
                "distanceMeters": round(total_distance, 2),
                "generator": "python-back-road-network",
                "fallbackStrategy": fallback_strategy,
                "roadTypes": request.roadTypes or [],
            },
        }
        version = request.version if request.version is not None else self._get_next_route_geo_version(route_id)
        route_geo_id: int | None = None
        saved = bool(request.saveAsVersion)
        if saved:
            status = request.status if request.status is not None else 1
            if bool(request.overwriteActive) and status == 1:
                self.repository.disable_route_geos_by_route_id(route_id)
            created = self.create_route_geo(
                TourRouteGeoCreateRequest(
                    routeId=route_id,
                    scenicAreaId=int(route["scenic_area_id"]),
                    geojson=self._json_dumps(geojson),
                    version=version,
                    status=status,
                )
            )
            route_geo_id = created.id
            self.repository.update_route(route_id, {"distance_meters": int(round(total_distance))})
        return RouteGeoGenerateVO(
            routeId=route_id,
            scenicAreaId=int(route["scenic_area_id"]),
            routeName=route.get("route_name"),
            version=version,
            saved=saved,
            routeGeoId=route_geo_id,
            distanceMeters=round(total_distance, 2),
            spotCount=len(spots),
            roadSegmentCount=road_segment_count,
            geojson=geojson,
            spots=spots,
            warnings=warnings,
        )

    def get_latest_agent_route_geo(self, user_id: int, scenic_area_id: int) -> AgentRouteGeoVO | None:
        if user_id <= 0:
            raise AppException("userId is required")
        if scenic_area_id <= 0:
            raise AppException("scenicAreaId is required")
        scenic_area = self.repository.get_scenic_area_by_id(scenic_area_id)
        if not scenic_area:
            raise AppException("Scenic area does not exist")
        row = self.repository.get_latest_agent_route_geo(user_id, scenic_area_id)
        return self._build_agent_route_geo_vo(row) if row else None

    def generate_agent_route_geo(
        self,
        payload: AgentRouteGeoGenerateRequest,
        request_context: dict[str, Any] | None = None,
    ) -> bool:
        if payload.userId <= 0:
            raise AppException("用户ID不能为空")
        scenic_name = self._clean_text(payload.scenicName)
        if not scenic_name:
            raise AppException("景区名称不能为空")
        spot_names = [name.strip() for name in payload.spotNames if name and name.strip()]
        if len(spot_names) < 2:
            raise AppException("定制路线至少需要 2 个有效景点")

        scenic_area = self._resolve_agent_scenic_area(scenic_name)
        spots = self._resolve_agent_route_spots(int(scenic_area["id"]), spot_names)
        route_name = self._clean_text(payload.routeName) or "智能定制路线"
        request = RouteGeoGenerateRequest(
            roadTypes=payload.roadTypes,
            snapToleranceMeters=payload.snapToleranceMeters,
            fallbackStrategy=payload.fallbackStrategy,
        )
        warnings: list[RouteGeoGenerateWarningVO] = []
        road_types = self._normalize_road_types(request.roadTypes)
        fallback_strategy = self._normalize_fallback_strategy(request.fallbackStrategy)
        snap_tolerance_meters = (
            DEFAULT_SNAP_TOLERANCE_METERS
            if request.snapToleranceMeters is None
            else request.snapToleranceMeters
        )
        if snap_tolerance_meters < 0:
            raise AppException("snapToleranceMeters cannot be negative")

        self._validate_route_spot_coordinates(spots)
        road_network = self._build_road_network(int(scenic_area["id"]), road_types, warnings)
        if not road_network.segments:
            raise AppException("当前景区没有可用于计算的道路")
        snapped_spots: list[SnappedSpot] = []
        for spot in spots:
            snapped_spot = self._snap_spot_to_road(spot, road_network)
            if snapped_spot.distance_meters > snap_tolerance_meters:
                if fallback_strategy == FALLBACK_FAIL:
                    raise AppException("Spot cannot be snapped to road and fallbackStrategy is FAIL")
                warnings.append(
                    RouteGeoGenerateWarningVO(
                        code="SPOT_SNAP_DISTANCE_EXCEEDED",
                        message=(
                            f"Spot {spot.spotName or spot.spotId} is {snapped_spot.distance_meters:.1f}m "
                            f"from nearest road, exceeding suggested tolerance {snap_tolerance_meters:.1f}m"
                        ),
                    )
                )
            snapped_spots.append(snapped_spot)
        coordinates, road_segment_count = self._build_route_path(snapped_spots, road_network, fallback_strategy, warnings)
        if len(coordinates) < 2:
            raise AppException("Route needs at least 2 distinct path points to build geojson")
        geojson = {
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [[point.lng, point.lat] for point in coordinates]},
            "properties": {
                "routeName": route_name,
                "generator": "python-back-agent-route",
                "fallbackStrategy": fallback_strategy,
                "roadTypes": sorted(road_types),
            },
        }
        now = datetime.now()
        context = request_context or {}
        self.repository.insert_agent_route_geo(
            {
                "user_id": payload.userId,
                "scenic_area_id": int(scenic_area["id"]),
                "route_name": route_name,
                "agent_session_code": self._clean_text(context.get("sessionCode")),
                "tenant_id": self._clean_text(context.get("tenantId")),
                "app_code": self._clean_text(context.get("appCode")),
                "assistant_code": self._clean_text(context.get("assistantCode")),
                "channel": self._clean_text(context.get("channel")),
                "end_user_id": self._clean_text(context.get("endUserId")),
                "request_context_json": json.dumps(context, ensure_ascii=False) if context else None,
                "geojson": json.dumps(geojson, ensure_ascii=False),
                "spot_ids_json": json.dumps([spot.spotId for spot in spots], ensure_ascii=False),
                "spot_names_json": json.dumps([spot.spotName for spot in spots], ensure_ascii=False),
                "distance_meters": round(self._calculate_line_distance(coordinates), 2),
                "spot_count": len(spots),
                "road_segment_count": road_segment_count,
                "create_time": now,
                "update_time": now,
            }
        )
        return True

    def create_interaction_log(self, payload: MapInteractionLogCreateRequest) -> int:
        if payload.scenicAreaId <= 0:
            raise AppException("scenicAreaId is required")
        if not payload.actionType or not payload.actionType.strip():
            raise AppException("actionType is required")
        scenic_area = self.repository.get_scenic_area_by_id(payload.scenicAreaId)
        if not scenic_area:
            raise AppException("Scenic area does not exist")
        return self.repository.insert_interaction_log(
            {
                "user_id": payload.userId,
                "session_id": self._clean_text(payload.sessionId),
                "scenic_area_id": payload.scenicAreaId,
                "spot_id": payload.spotId,
                "route_id": payload.routeId,
                "action_type": payload.actionType.strip(),
                "action_source": self._clean_text(payload.actionSource),
                "agent_result_json": self._clean_text(payload.agentResultJson),
                "remark": self._clean_text(payload.remark),
                "create_time": datetime.now(),
            }
        )

    def _clean_text(self, value: str | None) -> str | None:
        return value.strip() if value and value.strip() else None

    def _resolve_agent_scenic_area(self, scenic_name: str) -> dict[str, Any]:
        _, rows = self.repository.page_scenic_areas(
            offset=0,
            limit=20,
            scenic_name=scenic_name,
            status=1,
        )
        exact = [row for row in rows if row.get("scenic_name") == scenic_name]
        matched = exact or rows
        if not matched:
            raise AppException("未匹配到启用景区")
        if len(matched) > 1 and not exact:
            raise AppException("景区名称匹配到多个结果，请提供更准确的景区名称")
        return matched[0]

    def _resolve_agent_route_spots(self, scenic_area_id: int, spot_names: list[str]) -> list[RouteSpotDetailVO]:
        result: list[RouteSpotDetailVO] = []
        for index, spot_name in enumerate(spot_names):
            _, rows = self.repository.page_spots(
                offset=0,
                limit=20,
                scenic_area_id=scenic_area_id,
                spot_name=spot_name,
                status=1,
            )
            exact = [row for row in rows if row.get("spot_name") == spot_name]
            matched = exact or rows
            if not matched:
                raise AppException(f"未匹配到当前景区下的启用景点：{spot_name}")
            if len(matched) > 1 and not exact:
                raise AppException("景点名称匹配到多个结果，请提供更准确的景点名称")
            row = {
                **matched[0],
                "relation_id": None,
                "route_id": None,
                "spot_id": matched[0].get("id"),
                "sort_no": index,
                "is_must_visit": 0,
                "remark": None,
            }
            result.append(self._build_route_spot_detail_vo(row))
        return result

    def _put_nullable(self, target: dict[str, Any], key: str, value: Any) -> None:
        if value is not None:
            target[key] = value

    def _put_text_if_present(self, target: dict[str, Any], key: str, value: str | None) -> None:
        if value is not None and value.strip():
            target[key] = value.strip()

    def _replace_route_spots(
        self,
        route_id: int,
        scenic_area_id: int,
        route_spots: list[TourRouteSpotRequest] | None,
    ) -> None:
        self.repository.delete_route_spot_relations(route_id)
        if not route_spots:
            return
        payloads: list[dict[str, Any]] = []
        now = datetime.now()
        for item in route_spots:
            spot = self.repository.get_spot_by_id(item.spotId)
            if not spot:
                raise AppException(f"Spot {item.spotId} does not exist")
            if int(spot["scenic_area_id"]) != scenic_area_id:
                raise AppException(f"Spot {item.spotId} does not belong to scenic area {scenic_area_id}")
            payloads.append(
                {
                    "route_id": route_id,
                    "spot_id": item.spotId,
                    "sort_no": item.sortNo,
                    "stay_duration_minutes": item.stayDurationMinutes,
                    "is_must_visit": 0 if item.isMustVisit is None else item.isMustVisit,
                    "remark": self._clean_text(item.remark),
                    "create_time": now,
                }
            )
        self.repository.batch_insert_route_spots(payloads)

    def _get_next_route_geo_version(self, route_id: int) -> int:
        route_geos = self.repository.list_route_geos(route_id)
        versions = [int(row["version"]) for row in route_geos if row.get("version") is not None]
        return max(versions) + 1 if versions else 1

    def _json_dumps(self, data: dict[str, Any]) -> str:
        return json.dumps(data, ensure_ascii=False)

    def _haversine_meters(self, lng1: float, lat1: float, lng2: float, lat2: float) -> float:
        lng1_rad, lat1_rad, lng2_rad, lat2_rad = map(radians, [lng1, lat1, lng2, lat2])
        dlng = lng2_rad - lng1_rad
        dlat = lat2_rad - lat1_rad
        a = sin(dlat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlng / 2) ** 2
        return 2 * 6371008.8 * asin(sqrt(a))

    def _normalize_fallback_strategy(self, fallback_strategy: str | None) -> str:
        if not fallback_strategy or not fallback_strategy.strip():
            return FALLBACK_DIRECT_SEGMENT
        normalized = fallback_strategy.strip().upper()
        if normalized not in {FALLBACK_DIRECT_SEGMENT, FALLBACK_FAIL}:
            raise AppException("Unsupported fallbackStrategy")
        return normalized

    def _normalize_road_types(self, road_types: list[str] | None) -> set[str]:
        if not road_types:
            return set()
        return {item.strip().upper() for item in road_types if item and item.strip()}

    def _validate_route_spot_coordinates(self, spots: list[RouteSpotDetailVO]) -> None:
        for spot in spots:
            if spot.longitude is None or spot.latitude is None:
                raise AppException("Route contains spot without longitude/latitude")
            lng = float(spot.longitude)
            lat = float(spot.latitude)
            if lng < -180 or lng > 180 or lat < -90 or lat > 90:
                raise AppException("Route contains spot with invalid coordinate")

    def _build_road_network(
        self,
        scenic_area_id: int,
        road_types: set[str],
        warnings: list[RouteGeoGenerateWarningVO],
    ) -> RoadNetwork:
        network = RoadNetwork()
        for feature in self.repository.list_active_geo_features_by_scenic_area_id(scenic_area_id):
            if str(feature.get("feature_type") or "").upper() != FEATURE_TYPE_ROAD:
                continue
            feature_sub_type = str(feature.get("feature_sub_type") or "").upper()
            if road_types and feature_sub_type not in road_types:
                continue
            for line in self._parse_road_geojson(feature, warnings):
                for index in range(len(line) - 1):
                    from_point = line[index]
                    to_point = line[index + 1]
                    if self._same_point(from_point, to_point):
                        continue
                    from_node_id = network.find_or_create_node(from_point, self._haversine_points)
                    to_node_id = network.find_or_create_node(to_point, self._haversine_points)
                    network.add_edge(from_node_id, to_node_id, self._haversine_points)
                    network.segments.append(RoadSegment(from_point, to_point, from_node_id, to_node_id))
        return network

    def _parse_road_geojson(
        self,
        feature: dict[str, Any],
        warnings: list[RouteGeoGenerateWarningVO],
    ) -> list[list[GeoPoint]]:
        try:
            geojson = json.loads(feature.get("geojson") or "{}")
        except Exception as exc:
            raise AppException(f"Road geojson cannot be parsed: {exc.__class__.__name__}")
        lines: list[list[GeoPoint]] = []
        self._collect_line_strings(geojson, lines)
        if not lines:
            warnings.append(
                RouteGeoGenerateWarningVO(
                    code="ROAD_GEOMETRY_IGNORED",
                    message=f"Road feature {feature.get('feature_name') or feature.get('id')} is not line geometry and was ignored",
                )
            )
        return lines

    def _collect_line_strings(self, geojson: Any, lines: list[list[GeoPoint]]) -> None:
        if not isinstance(geojson, dict):
            return
        geometry_type = str(geojson.get("type") or "")
        if geometry_type.lower() == "feature":
            geometry = geojson.get("geometry")
            if geometry is not None:
                self._collect_line_strings(geometry, lines)
            return
        if geometry_type.lower() == "featurecollection":
            for feature in geojson.get("features") or []:
                self._collect_line_strings(feature, lines)
            return
        if geometry_type.lower() == "linestring":
            line = self._parse_line_string_coordinates(geojson.get("coordinates"))
            if len(line) >= 2:
                lines.append(line)
            return
        if geometry_type.lower() == "multilinestring":
            for coordinate_group in geojson.get("coordinates") or []:
                line = self._parse_line_string_coordinates(coordinate_group)
                if len(line) >= 2:
                    lines.append(line)

    def _parse_line_string_coordinates(self, coordinates: Any) -> list[GeoPoint]:
        line: list[GeoPoint] = []
        if not isinstance(coordinates, list):
            return line
        for point in coordinates:
            if not isinstance(point, list) or len(point) < 2:
                continue
            try:
                lng = float(point[0])
                lat = float(point[1])
            except (TypeError, ValueError):
                continue
            if -180 <= lng <= 180 and -90 <= lat <= 90:
                line.append(GeoPoint(lng, lat))
        return line

    def _snap_spot_to_road(self, spot: RouteSpotDetailVO, road_network: RoadNetwork) -> SnappedSpot:
        spot_point = GeoPoint(float(spot.longitude), float(spot.latitude))
        nearest: ProjectionResult | None = None
        for segment in road_network.segments:
            projection = self._project_point_to_segment(spot_point, segment)
            if nearest is None or projection.distance_meters < nearest.distance_meters:
                nearest = projection
        if nearest is None:
            raise AppException("Current scenic area has no usable road geometry")
        snapped_node_id = road_network.find_or_create_node(nearest.projected_point, self._haversine_points)
        road_network.add_edge(snapped_node_id, nearest.segment.from_node_id, self._haversine_points)
        road_network.add_edge(snapped_node_id, nearest.segment.to_node_id, self._haversine_points)
        return SnappedSpot(spot, snapped_node_id, nearest.projected_point, nearest.distance_meters)

    def _project_point_to_segment(self, point: GeoPoint, segment: RoadSegment) -> ProjectionResult:
        lat_rad = radians((segment.from_point.lat + segment.to_point.lat + point.lat) / 3.0)
        scale_x = cos(lat_rad) * 111320.0
        scale_y = 110540.0
        ax = segment.from_point.lng * scale_x
        ay = segment.from_point.lat * scale_y
        bx = segment.to_point.lng * scale_x
        by = segment.to_point.lat * scale_y
        px = point.lng * scale_x
        py = point.lat * scale_y
        dx = bx - ax
        dy = by - ay
        length_squared = dx * dx + dy * dy
        t = 0.0 if length_squared == 0 else ((px - ax) * dx + (py - ay) * dy) / length_squared
        t = max(0.0, min(1.0, t))
        projected_point = GeoPoint(
            segment.from_point.lng + (segment.to_point.lng - segment.from_point.lng) * t,
            segment.from_point.lat + (segment.to_point.lat - segment.from_point.lat) * t,
        )
        return ProjectionResult(segment, projected_point, self._haversine_points(point, projected_point))

    def _build_route_path(
        self,
        snapped_spots: list[SnappedSpot],
        road_network: RoadNetwork,
        fallback_strategy: str,
        warnings: list[RouteGeoGenerateWarningVO],
    ) -> tuple[list[GeoPoint], int]:
        coordinates: list[GeoPoint] = []
        road_segment_count = 0
        for index in range(len(snapped_spots) - 1):
            start = snapped_spots[index]
            end = snapped_spots[index + 1]
            node_path = self._shortest_path(road_network, start.node_id, end.node_id)
            if not node_path:
                if fallback_strategy == FALLBACK_FAIL:
                    raise AppException("Adjacent spots are not connected by road and fallbackStrategy is FAIL")
                warnings.append(
                    RouteGeoGenerateWarningVO(
                        code="ROAD_PATH_NOT_CONNECTED",
                        message=f"No connected road path between {start.spot.spotName or start.spot.spotId} and {end.spot.spotName or end.spot.spotId}; direct segment used",
                    )
                )
                segment_coordinates = [start.point, end.point]
            else:
                segment_coordinates = [road_network.nodes[node_id] for node_id in node_path]
                road_segment_count += max(len(node_path) - 1, 0)
            self._append_coordinates(coordinates, segment_coordinates)
        return coordinates, road_segment_count

    def _shortest_path(self, road_network: RoadNetwork, start_node_id: int, end_node_id: int) -> list[int]:
        if start_node_id == end_node_id:
            return [start_node_id]
        distances: dict[int, float] = {start_node_id: 0.0}
        previous: dict[int, int] = {}
        visited: set[int] = set()
        queue: list[tuple[float, int]] = [(0.0, start_node_id)]
        while queue:
            current_distance, node_id = heapq.heappop(queue)
            if node_id in visited:
                continue
            visited.add(node_id)
            if node_id == end_node_id:
                break
            for next_node_id, weight in road_network.adjacency.get(node_id, []):
                if next_node_id in visited:
                    continue
                next_distance = current_distance + weight
                if next_distance < distances.get(next_node_id, float("inf")):
                    distances[next_node_id] = next_distance
                    previous[next_node_id] = node_id
                    heapq.heappush(queue, (next_distance, next_node_id))
        if end_node_id not in distances:
            return []
        path = [end_node_id]
        current = end_node_id
        while current != start_node_id:
            current = previous[current]
            path.append(current)
        path.reverse()
        return path

    def _append_coordinates(self, target: list[GeoPoint], segment: list[GeoPoint]) -> None:
        if not segment:
            return
        if not target:
            target.extend(segment)
            return
        start_index = 1 if self._same_point(target[-1], segment[0]) else 0
        target.extend(segment[start_index:])

    def _same_point(self, left: GeoPoint, right: GeoPoint) -> bool:
        return self._haversine_points(left, right) <= 0.01

    def _calculate_line_distance(self, coordinates: list[GeoPoint]) -> float:
        total = 0.0
        for index in range(len(coordinates) - 1):
            total += self._haversine_points(coordinates[index], coordinates[index + 1])
        return total

    def _haversine_points(self, left: GeoPoint, right: GeoPoint) -> float:
        return self._haversine_meters(left.lng, left.lat, right.lng, right.lat)

    def _build_scenic_area_vo(self, row: dict[str, Any]) -> ScenicAreaVO:
        return ScenicAreaVO(
            id=int(row["id"]),
            scenicName=row.get("scenic_name"),
            scenicCode=row.get("scenic_code"),
            province=row.get("province"),
            city=row.get("city"),
            district=row.get("district"),
            address=row.get("address"),
            longitude=row.get("longitude"),
            latitude=row.get("latitude"),
            description=row.get("description"),
            openingHours=row.get("opening_hours"),
            contactPhone=row.get("contact_phone"),
            coverImageUrl=row.get("cover_image_url"),
            mapBaseImageUrl=row.get("map_base_image_url"),
            mapCenterLng=row.get("map_center_lng"),
            mapCenterLat=row.get("map_center_lat"),
            defaultZoom=row.get("default_zoom"),
            minZoom=row.get("min_zoom"),
            maxZoom=row.get("max_zoom"),
            mapBoundsJson=row.get("map_bounds_json"),
            status=row.get("status"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_spot_vo(self, row: dict[str, Any]) -> ScenicSpotVO:
        return ScenicSpotVO(
            id=int(row["id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            spotName=row.get("spot_name"),
            poiType=row.get("poi_type"),
            iconType=row.get("icon_type"),
            spotCode=row.get("spot_code"),
            shortIntro=row.get("short_intro"),
            description=row.get("description"),
            longitude=row.get("longitude"),
            latitude=row.get("latitude"),
            stayDurationMinutes=row.get("stay_duration_minutes"),
            openingHours=row.get("opening_hours"),
            coverImageUrl=row.get("cover_image_url"),
            audioUrl=row.get("audio_url"),
            videoUrl=row.get("video_url"),
            knowledgeDocId=row.get("knowledge_doc_id"),
            recommendedLevel=row.get("recommended_level"),
            sortNo=row.get("sort_no"),
            status=row.get("status"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
            reservationEnabled=row.get("reservation_enabled"),
            reservationNotice=row.get("reservation_notice"),
            advanceReservationDays=row.get("advance_reservation_days"),
            minAdvanceMinutes=row.get("min_advance_minutes"),
        )

    def _build_geo_feature_vo(self, row: dict[str, Any]) -> ScenicGeoFeatureVO:
        return ScenicGeoFeatureVO(
            id=int(row["id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            featureName=row.get("feature_name"),
            featureType=row.get("feature_type"),
            geometryType=row.get("geometry_type"),
            featureSubType=row.get("feature_sub_type"),
            lengthMeters=row.get("length_meters"),
            propertiesJson=row.get("properties_json"),
            geojson=row.get("geojson"),
            status=row.get("status"),
            deleted=row.get("deleted"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_map_route_vo(self, row: dict[str, Any]) -> MapRouteVO:
        return MapRouteVO(
            id=int(row["id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            routeName=row.get("route_name"),
            routeType=row.get("route_type"),
            suitableCrowd=row.get("suitable_crowd"),
            durationMinutes=row.get("duration_minutes"),
            distanceMeters=row.get("distance_meters"),
            description=row.get("description"),
            recommendedReason=row.get("recommended_reason"),
            geojson=row.get("geojson"),
            geoVersion=row.get("geo_version"),
        )

    def _build_route_vo(self, row: dict[str, Any]) -> TourRouteVO:
        return TourRouteVO(
            id=int(row["id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            routeName=row.get("route_name"),
            routeType=row.get("route_type"),
            suitableCrowd=row.get("suitable_crowd"),
            durationMinutes=row.get("duration_minutes"),
            distanceMeters=row.get("distance_meters"),
            description=row.get("description"),
            recommendedReason=row.get("recommended_reason"),
            status=row.get("status"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_route_geo_vo(self, row: dict[str, Any]) -> TourRouteGeoVO:
        return TourRouteGeoVO(
            id=int(row["id"]),
            routeId=int(row["route_id"]),
            scenicAreaId=int(row["scenic_area_id"]) if row.get("scenic_area_id") is not None else None,
            geojson=row.get("geojson"),
            version=row.get("version"),
            status=row.get("status"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_agent_route_geo_vo(self, row: dict[str, Any]) -> AgentRouteGeoVO:
        return AgentRouteGeoVO(
            id=int(row["id"]),
            userId=int(row["user_id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            routeName=row.get("route_name"),
            agentSessionCode=row.get("agent_session_code"),
            tenantId=row.get("tenant_id"),
            appCode=row.get("app_code"),
            assistantCode=row.get("assistant_code"),
            channel=row.get("channel"),
            endUserId=row.get("end_user_id"),
            requestContextJson=row.get("request_context_json"),
            geojson=row.get("geojson"),
            spotIdsJson=row.get("spot_ids_json"),
            spotNamesJson=row.get("spot_names_json"),
            distanceMeters=row.get("distance_meters"),
            spotCount=row.get("spot_count"),
            roadSegmentCount=row.get("road_segment_count"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_route_spot_detail_vo(self, row: dict[str, Any]) -> RouteSpotDetailVO:
        return RouteSpotDetailVO(
            relationId=int(row["relation_id"]) if row.get("relation_id") is not None else None,
            routeId=int(row["route_id"]) if row.get("route_id") is not None else None,
            spotId=int(row["spot_id"]) if row.get("spot_id") is not None else None,
            sortNo=row.get("sort_no"),
            stayDurationMinutes=row.get("stay_duration_minutes"),
            isMustVisit=row.get("is_must_visit"),
            remark=row.get("remark"),
            spotName=row.get("spot_name"),
            poiType=row.get("poi_type"),
            iconType=row.get("icon_type"),
            spotCode=row.get("spot_code"),
            shortIntro=row.get("short_intro"),
            description=row.get("description"),
            coverImageUrl=row.get("cover_image_url"),
            audioUrl=row.get("audio_url"),
            videoUrl=row.get("video_url"),
            knowledgeDocId=row.get("knowledge_doc_id"),
            recommendedLevel=row.get("recommended_level"),
            longitude=row.get("longitude"),
            latitude=row.get("latitude"),
        )
