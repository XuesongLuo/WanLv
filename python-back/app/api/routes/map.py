from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, require_admin
from app.core.response import success_response
from app.db.session import get_db
from app.domain.map.schemas import (
    AgentRouteGeoGenerateRequest,
    MapInteractionLogCreateRequest,
    RouteGeoGenerateRequest,
    ScenicAreaCreateRequest,
    ScenicAreaUpdateRequest,
    ScenicGeoFeatureCreateRequest,
    ScenicGeoFeatureUpdateRequest,
    ScenicSpotCreateRequest,
    ScenicSpotUpdateRequest,
    TourRouteCreateRequest,
    TourRouteGeoCreateRequest,
    TourRouteGeoUpdateRequest,
    TourRouteUpdateRequest,
)
from app.services.map_service import MapService

router = APIRouter(prefix="/map")


@router.post("/scenic-areas")
async def create_scenic_area(
    payload: ScenicAreaCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).create_scenic_area(payload).model_dump())


@router.get("/scenic-areas/page")
async def page_scenic_areas(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    current: int | None = Query(default=None),
    size: int | None = Query(default=None),
    scenicName: str | None = Query(default=None),
    status: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    resolved_page_num = current if current and current > 0 else pageNum
    resolved_page_size = size if size and size > 0 else pageSize
    return success_response(
        MapService(db).page_scenic_areas(resolved_page_num, resolved_page_size, scenicName, status).model_dump()
    )


@router.get("/scenic-areas/{scenic_area_id}")
async def get_scenic_area_detail(
    scenic_area_id: int,
    db: Session = Depends(get_db),
):
    return success_response(MapService(db).get_scenic_area_by_id(scenic_area_id).model_dump())


@router.put("/scenic-areas")
async def update_scenic_area(
    payload: ScenicAreaUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).update_scenic_area(payload).model_dump())


@router.delete("/scenic-areas/{scenic_area_id}")
async def delete_scenic_area(
    scenic_area_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    MapService(db).delete_scenic_area(scenic_area_id)
    return success_response()


@router.get("/spots/page")
async def page_spots(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    current: int | None = Query(default=None),
    size: int | None = Query(default=None),
    scenicAreaId: int | None = Query(default=None),
    spotName: str | None = Query(default=None),
    status: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    resolved_page_num = current if current and current > 0 else pageNum
    resolved_page_size = size if size and size > 0 else pageSize
    return success_response(
        MapService(db).page_spots(
            resolved_page_num,
            resolved_page_size,
            scenicAreaId,
            spotName,
            status,
        ).model_dump()
    )


@router.get("/routes/page")
async def page_routes(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    current: int | None = Query(default=None),
    size: int | None = Query(default=None),
    scenicAreaId: int | None = Query(default=None),
    routeName: str | None = Query(default=None),
    status: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    resolved_page_num = current if current and current > 0 else pageNum
    resolved_page_size = size if size and size > 0 else pageSize
    return success_response(
        MapService(db).page_routes(
            resolved_page_num,
            resolved_page_size,
            scenicAreaId,
            routeName,
            status,
        ).model_dump()
    )


@router.get("/spots/{spot_id}")
async def get_spot_detail(
    spot_id: int,
    db: Session = Depends(get_db),
):
    return success_response(MapService(db).get_spot_detail(spot_id).model_dump())


@router.post("/routes")
async def create_route(
    payload: TourRouteCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).create_route(payload).model_dump())


@router.put("/routes")
async def update_route(
    payload: TourRouteUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).update_route(payload).model_dump())


@router.get("/routes/{route_id}")
async def get_route_detail(
    route_id: int,
    db: Session = Depends(get_db),
):
    return success_response(MapService(db).get_route_detail(route_id).model_dump())


@router.delete("/routes/{route_id}")
async def delete_route(
    route_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    MapService(db).delete_route(route_id)
    return success_response()


@router.post("/spots")
async def create_spot(
    payload: ScenicSpotCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).create_spot(payload).model_dump())


@router.put("/spots")
async def update_spot(
    payload: ScenicSpotUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).update_spot(payload).model_dump())


@router.delete("/spots/{spot_id}")
async def delete_spot(
    spot_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    MapService(db).delete_spot(spot_id)
    return success_response()


@router.get("/init/{scenic_area_id}")
async def get_map_init_data(
    scenic_area_id: int,
    db: Session = Depends(get_db),
):
    return success_response(MapService(db).get_map_init_data(scenic_area_id).model_dump())


@router.get("/geo-features")
async def list_geo_features(
    scenicAreaId: int = Query(...),
    db: Session = Depends(get_db),
):
    return success_response([item.model_dump() for item in MapService(db).list_geo_features(scenicAreaId)])


@router.post("/geo-features")
async def create_geo_feature(
    payload: ScenicGeoFeatureCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).create_geo_feature(payload).model_dump())


@router.put("/geo-features")
async def update_geo_feature(
    payload: ScenicGeoFeatureUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).update_geo_feature(payload).model_dump())


@router.delete("/geo-features/{feature_id}")
async def delete_geo_feature(
    feature_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    MapService(db).delete_geo_feature(feature_id)
    return success_response()


@router.get("/route-geos/route/{route_id}")
async def list_route_geos(
    route_id: int,
    db: Session = Depends(get_db),
):
    return success_response([item.model_dump() for item in MapService(db).list_route_geos(route_id)])


@router.post("/route-geos")
async def create_route_geo(
    payload: TourRouteGeoCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).create_route_geo(payload).model_dump())


@router.put("/route-geos")
async def update_route_geo(
    payload: TourRouteGeoUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).update_route_geo(payload).model_dump())


@router.post("/routes/{route_id}/geo/generate")
async def generate_route_geo(
    route_id: int,
    payload: RouteGeoGenerateRequest | None = None,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(MapService(db).generate_route_geo(route_id, payload).model_dump())


@router.post("/agent/routes/geo/generate")
async def generate_agent_route_geo(
    payload: AgentRouteGeoGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    context = {
        "sessionCode": request.headers.get("X-Agent-Session-Code"),
        "tenantId": request.headers.get("X-Agent-Tenant-Id"),
        "appCode": request.headers.get("X-Agent-App-Code"),
        "assistantCode": request.headers.get("X-Agent-Assistant-Code"),
        "channel": request.headers.get("X-Agent-Channel"),
        "endUserId": request.headers.get("X-Agent-End-User-Id"),
        "userId": request.headers.get("X-Agent-User-Id"),
        "scenicAreaId": request.headers.get("X-Agent-Scenic-Area-Id"),
    }
    return success_response(MapService(db).generate_agent_route_geo(payload, context))


@router.get("/agent-route-geos/latest")
async def get_latest_agent_route_geo(
    userId: int = Query(...),
    scenicAreaId: int = Query(...),
    db: Session = Depends(get_db),
):
    result = MapService(db).get_latest_agent_route_geo(userId, scenicAreaId)
    return success_response(result.model_dump() if result else None)


@router.post("/interaction-logs")
async def create_interaction_log(
    payload: MapInteractionLogCreateRequest,
    db: Session = Depends(get_db),
):
    return success_response(MapService(db).create_interaction_log(payload))
