from __future__ import annotations

from datetime import date, time

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user, require_admin, require_self
from app.core.response import success_response
from app.db.session import get_db
from app.domain.reservation.schemas import (
    SpotReservationCancelRequest,
    SpotReservationCreateRequest,
    SpotReservationRuleCreateRequest,
    SpotReservationRuleStatusRequest,
    SpotReservationRuleUpdateRequest,
    SpotReservationSlotCreateRequest,
    SpotReservationSlotGenerateRequest,
    SpotReservationSlotUpdateRequest,
)
from app.services.reservation_service import ReservationService

router = APIRouter(prefix="/reservation")


@router.get("/spots/enabled")
async def list_reservation_enabled_spots(
    scenicAreaId: int | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return success_response(
        [
            item.model_dump()
            for item in ReservationService(db).list_reservation_enabled_spots(scenicAreaId, keyword)
        ]
    )


@router.get("/agent/spots/enabled")
async def list_agent_reservation_enabled_spots(
    scenicAreaId: int | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return success_response(
        [
            item.model_dump()
            for item in ReservationService(db).list_reservation_enabled_spots(scenicAreaId, keyword)
        ]
    )


@router.get("/agent/spots/search")
async def search_agent_reservation_spots(
    keyword: str = Query(...),
    scenicAreaId: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return success_response(ReservationService(db).search_agent_reservation_spots(scenicAreaId, keyword))


@router.get("/slots")
async def list_available_slots(
    spotId: int = Query(...),
    visitDate: date = Query(...),
    db: Session = Depends(get_db),
):
    return success_response(ReservationService(db).list_available_slots(spotId, visitDate).model_dump())


@router.get("/agent/slots/match")
async def match_agent_reservation_slot(
    spotId: int = Query(...),
    visitDate: date = Query(...),
    targetTime: time | None = Query(default=None),
    visitorCount: int = Query(default=1),
    db: Session = Depends(get_db),
):
    return success_response(
        ReservationService(db).match_agent_reservation_slot(spotId, visitDate, targetTime, visitorCount)
    )


@router.get("/agent/slots/recommend")
async def recommend_agent_reservation_slots(
    spotId: int = Query(...),
    startDate: date = Query(...),
    days: int = Query(default=7),
    targetTime: time | None = Query(default=None),
    visitorCount: int = Query(default=1),
    limit: int = Query(default=5),
    db: Session = Depends(get_db),
):
    return success_response(
        ReservationService(db).recommend_agent_reservation_slots(
            spotId,
            startDate,
            days,
            targetTime,
            visitorCount,
            limit,
        )
    )


@router.post("/orders")
async def create_order(
    payload: SpotReservationCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self(payload.userId, current_user)
    return success_response(ReservationService(db).create_order(payload).model_dump())


@router.post("/agent/orders")
async def create_agent_reservation_order(
    payload: SpotReservationCreateRequest,
    db: Session = Depends(get_db),
):
    return success_response(ReservationService(db).create_agent_reservation_order(payload))


@router.get("/orders/my")
async def page_my_orders(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    userId: int = Query(...),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self(userId, current_user)
    return success_response(ReservationService(db).page_my_orders(pageNum, pageSize, userId, status).model_dump())


@router.get("/agent/orders/recent")
async def list_agent_recent_orders(
    userId: int = Query(...),
    status: str | None = Query(default=None),
    limit: int = Query(default=5),
    db: Session = Depends(get_db),
):
    return success_response(ReservationService(db).list_agent_recent_orders(userId, status, limit))


@router.post("/orders/{reservation_no}/cancel")
async def cancel_order(
    reservation_no: str,
    payload: SpotReservationCancelRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    require_self(payload.userId, current_user)
    return success_response(ReservationService(db).cancel_order(reservation_no, payload))


@router.post("/agent/orders/{reservation_no}/cancel")
async def cancel_agent_reservation_order(
    reservation_no: str,
    payload: SpotReservationCancelRequest,
    db: Session = Depends(get_db),
):
    return success_response(ReservationService(db).cancel_agent_reservation_order(reservation_no, payload))


@router.get("/admin/rules")
async def page_rules(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    scenicAreaId: int | None = Query(default=None),
    spotId: int | None = Query(default=None),
    status: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(
        ReservationService(db).page_rules(pageNum, pageSize, scenicAreaId, spotId, status).model_dump()
    )


@router.post("/admin/rules")
async def create_rule(
    payload: SpotReservationRuleCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).create_rule(payload).model_dump())


@router.put("/admin/rules/{rule_id}")
async def update_rule(
    rule_id: int,
    payload: SpotReservationRuleUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).update_rule(rule_id, payload).model_dump())


@router.put("/admin/rules/{rule_id}/status")
async def update_rule_status(
    rule_id: int,
    payload: SpotReservationRuleStatusRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).update_rule_status(rule_id, payload))


@router.get("/admin/slots")
async def page_slots(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    scenicAreaId: int | None = Query(default=None),
    spotId: int | None = Query(default=None),
    visitDate: date | None = Query(default=None),
    startDate: date | None = Query(default=None),
    endDate: date | None = Query(default=None),
    status: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(
        ReservationService(db).page_slots(
            pageNum,
            pageSize,
            scenicAreaId,
            spotId,
            visitDate,
            startDate,
            endDate,
            status,
        ).model_dump()
    )


@router.post("/admin/slots")
async def create_slot(
    payload: SpotReservationSlotCreateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).create_slot(payload).model_dump())


@router.put("/admin/slots/{slot_id}")
async def update_slot(
    slot_id: int,
    payload: SpotReservationSlotUpdateRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).update_slot(slot_id, payload).model_dump())


@router.post("/admin/slots/generate")
async def generate_slots(
    payload: SpotReservationSlotGenerateRequest | None = None,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).generate_slots(payload).model_dump())


@router.get("/admin/orders")
async def page_admin_orders(
    pageNum: int = Query(default=1),
    pageSize: int = Query(default=10),
    scenicAreaId: int | None = Query(default=None),
    spotId: int | None = Query(default=None),
    userId: int | None = Query(default=None),
    visitDate: date | None = Query(default=None),
    status: str | None = Query(default=None),
    sourceType: str | None = Query(default=None),
    reservationNo: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(
        ReservationService(db).page_admin_orders(
            pageNum,
            pageSize,
            scenicAreaId,
            spotId,
            userId,
            visitDate,
            status,
            sourceType,
            reservationNo,
        ).model_dump()
    )


@router.post("/admin/orders/{reservation_no}/enter")
async def enter_order(
    reservation_no: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(ReservationService(db).enter_order(reservation_no))


@router.get("/admin/dashboard")
async def get_admin_dashboard(
    scenicAreaId: int | None = Query(default=None),
    date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return success_response(
        ReservationService(db).get_admin_dashboard(scenicAreaId, date).model_dump()
    )
