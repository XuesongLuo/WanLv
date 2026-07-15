from __future__ import annotations

import secrets
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.domain.reservation.schemas import (
    ReservationDashboardCapacitySpotVO,
    ReservationDashboardHeatSpotVO,
    ReservationDashboardHotSpotRankVO,
    ReservationDashboardLiveActivityVO,
    ReservationDashboardPeakTimeVO,
    ReservationDashboardScenicAreaOptionVO,
    ReservationDashboardSourceDistributionVO,
    ReservationDashboardStatusDistributionVO,
    ReservationDashboardSummaryVO,
    ReservationDashboardTrendVO,
    ReservationDashboardVO,
    ReservationDashboardWarningVO,
    ReservationEnabledSpotVO,
    ReservationVisitorRequest,
    ReservationVisitorVO,
    SpotReservationCancelRequest,
    SpotReservationCreateRequest,
    SpotReservationGenerateVO,
    SpotReservationOrderVO,
    SpotReservationRuleCreateRequest,
    SpotReservationRuleStatusRequest,
    SpotReservationRuleUpdateRequest,
    SpotReservationRuleVO,
    SpotReservationSlotCreateRequest,
    SpotReservationSlotGenerateRequest,
    SpotReservationSlotUpdateRequest,
    SpotReservationSlotVO,
    SpotReservationSlotsQueryVO,
)
from app.domain.user.identity_utils import hash_id_card_no, is_valid_id_card_no, mask_id_card_no, normalize_id_card_no
from app.domain.user.schemas import PageResultVO
from app.repositories.reservation_repository import ReservationRepository

STATUS_PENDING = "PENDING"
STATUS_CONFIRMED = "CONFIRMED"
STATUS_ENTERED = "ENTERED"
STATUS_CANCELLED = "CANCELLED"
STATUS_COMPLETED = "COMPLETED"
STATUS_EXPIRED = "EXPIRED"

SOURCE_FRONTEND = "FRONTEND"
SOURCE_AGENT = "AGENT"
SOURCE_NAME_MAP = {
    "FRONTEND": "前台",
    "AGENT": "Agent",
    "ADMIN": "后台",
}
STATUS_NAME_MAP = {
    STATUS_CONFIRMED: "已预约",
    STATUS_PENDING: "待确认",
    STATUS_ENTERED: "已入园",
    STATUS_COMPLETED: "已完成",
    STATUS_CANCELLED: "已取消",
    STATUS_EXPIRED: "已过期",
}
STATUS_COLOR_MAP = {
    STATUS_CONFIRMED: "#0f9f96",
    STATUS_PENDING: "#ff9f1c",
    STATUS_ENTERED: "#2296f3",
    STATUS_COMPLETED: "#37b65f",
    STATUS_CANCELLED: "#ff4d4f",
    STATUS_EXPIRED: "#8b9bb2",
}


class ReservationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = ReservationRepository(session)

    def list_reservation_enabled_spots(
        self,
        scenic_area_id: int | None,
        keyword: str | None,
    ) -> list[ReservationEnabledSpotVO]:
        return [
            ReservationEnabledSpotVO(
                spotId=int(row["spot_id"]),
                scenicAreaId=int(row["scenic_area_id"]),
                spotName=row.get("spot_name"),
                shortIntro=row.get("short_intro"),
                reservationEnabled=row.get("reservation_enabled"),
                reservationNotice=row.get("reservation_notice"),
                advanceReservationDays=row.get("advance_reservation_days"),
                minAdvanceMinutes=row.get("min_advance_minutes"),
            )
            for row in self.repository.list_reservation_enabled_spots(
                scenic_area_id,
                keyword.strip() if keyword and keyword.strip() else None,
            )
        ]

    def search_agent_reservation_spots(self, scenic_area_id: int | None, keyword: str) -> list[dict[str, Any]]:
        safe_keyword = self._clean_text(keyword)
        if not safe_keyword:
            raise AppException("景点名称关键词不能为空")
        rows = self.repository.list_reservation_enabled_spots(scenic_area_id, safe_keyword)
        return [
            {
                "spotId": int(row["spot_id"]),
                "spotName": row.get("spot_name"),
                "scenicAreaId": int(row["scenic_area_id"]),
                "scenicName": row.get("scenic_name"),
                "reservationEnabled": row.get("reservation_enabled"),
                "reservationNotice": row.get("reservation_notice"),
                "advanceReservationDays": row.get("advance_reservation_days"),
                "minAdvanceMinutes": row.get("min_advance_minutes"),
                "matchType": self._resolve_spot_match_type(str(row.get("spot_name") or ""), safe_keyword),
                "confidence": self._calculate_spot_confidence(str(row.get("spot_name") or ""), safe_keyword),
            }
            for row in rows
        ]

    def match_agent_reservation_slot(
        self,
        spot_id: int,
        visit_date: date,
        target_time: time | None,
        visitor_count: int | None,
    ) -> dict[str, Any]:
        required_count = visitor_count if visitor_count and visitor_count > 0 else 1
        query = self.list_available_slots(spot_id, visit_date)
        candidate_slots = [
            slot
            for slot in query.slots
            if slot.available and int(slot.remainingCount or 0) >= required_count
        ]
        candidate_payload = [slot.model_dump() for slot in candidate_slots]
        if not candidate_slots:
            return {
                "matchedSlot": None,
                "candidateSlots": candidate_payload,
                "matchType": "NO_AVAILABLE",
                "replyText": f"{query.spotName or '该景点'}在{visit_date.isoformat()}暂无满足{required_count}人的可预约时段。",
            }
        if target_time is None:
            matched_slot = candidate_slots[0]
            return {
                "matchedSlot": matched_slot.model_dump(),
                "candidateSlots": candidate_payload,
                "matchType": "FIRST_AVAILABLE",
                "replyText": self._build_slot_match_reply(query.spotName, matched_slot, required_count, False, None),
            }
        exact_slot = next(
            (
                slot
                for slot in candidate_slots
                if slot.startTime is not None
                and slot.endTime is not None
                and slot.startTime <= target_time < slot.endTime
            ),
            None,
        )
        if exact_slot is not None:
            return {
                "matchedSlot": exact_slot.model_dump(),
                "candidateSlots": candidate_payload,
                "matchType": "EXACT",
                "replyText": self._build_slot_match_reply(query.spotName, exact_slot, required_count, True, target_time),
            }
        nearest_slot = min(candidate_slots, key=lambda slot: self._calculate_slot_distance_seconds(slot, target_time))
        return {
            "matchedSlot": nearest_slot.model_dump(),
            "candidateSlots": candidate_payload,
            "matchType": "NEAREST",
            "replyText": self._build_slot_match_reply(query.spotName, nearest_slot, required_count, False, target_time),
        }

    def recommend_agent_reservation_slots(
        self,
        spot_id: int,
        start_date: date,
        days: int | None,
        target_time: time | None,
        visitor_count: int | None,
        limit: int | None,
    ) -> dict[str, Any]:
        required_count = visitor_count if visitor_count and visitor_count > 0 else 1
        query_days = min(max(days or 7, 1), 30)
        result_limit = min(max(limit or 5, 1), 20)
        begin_date = max(start_date, date.today())
        recommended: list[SpotReservationSlotVO] = []
        for offset in range(query_days):
            if len(recommended) >= result_limit:
                break
            query = self.list_available_slots(spot_id, begin_date + timedelta(days=offset))
            day_slots = [
                slot
                for slot in query.slots
                if slot.available and int(slot.remainingCount or 0) >= required_count
            ]
            if target_time is not None:
                day_slots.sort(key=lambda slot: self._calculate_slot_distance_seconds(slot, target_time))
            for slot in day_slots:
                if len(recommended) >= result_limit:
                    break
                recommended.append(slot)
        return {
            "recommendedSlots": [slot.model_dump() for slot in recommended],
            "replyText": self._build_recommend_slots_reply(recommended, required_count),
        }

    def create_agent_reservation_order(self, payload: SpotReservationCreateRequest) -> dict[str, Any]:
        order = self.create_order(
            SpotReservationCreateRequest(
                **{
                    **payload.model_dump(),
                    "sourceType": SOURCE_AGENT,
                }
            )
        )
        return {
            "success": True,
            "reservationNo": order.reservationNo,
            "status": order.status,
            "scenicAreaId": order.scenicAreaId,
            "scenicName": order.scenicName,
            "spotId": order.spotId,
            "spotName": order.spotName,
            "slotId": order.slotId,
            "visitDate": order.visitDate,
            "startTime": order.startTime,
            "endTime": order.endTime,
            "visitorCount": order.visitorCount,
            "replyText": f"预约成功，预约编号 {order.reservationNo}。",
        }

    def list_agent_recent_orders(self, user_id: int, status: str | None, limit: int | None) -> list[dict[str, Any]]:
        safe_limit = min(max(limit or 5, 1), 20)
        return self.page_my_orders(1, safe_limit, user_id, status).records

    def cancel_agent_reservation_order(self, reservation_no: str, payload: SpotReservationCancelRequest) -> dict[str, Any]:
        success = self.cancel_order(reservation_no, payload)
        return {
            "success": success,
            "reservationNo": reservation_no,
            "replyText": f"已为你取消预约，预约编号 {reservation_no}。" if success else "预约取消失败。",
        }

    def page_rules(
        self,
        page_num: int,
        page_size: int,
        scenic_area_id: int | None,
        spot_id: int | None,
        status: int | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_rules(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_area_id=scenic_area_id,
            spot_id=spot_id,
            status=status,
        )
        return PageResultVO(total=total, records=[self._build_rule_vo(row).model_dump() for row in rows])

    def create_rule(self, payload: SpotReservationRuleCreateRequest) -> SpotReservationRuleVO:
        self._validate_rule_create(payload)
        now = datetime.now()
        rule_id = self.repository.insert_rule(
            {
                "scenic_area_id": payload.scenicAreaId,
                "spot_id": payload.spotId,
                "start_time": payload.startTime,
                "end_time": payload.endTime,
                "total_capacity": payload.totalCapacity,
                "week_days": self._clean_text(payload.weekDays),
                "advance_days": 7 if payload.advanceDays is None else payload.advanceDays,
                "status": 1,
                "remark": self._clean_text(payload.remark),
                "create_by": payload.createBy,
                "create_time": now,
                "update_by": payload.createBy,
                "update_time": now,
            }
        )
        return self._build_rule_vo(self._require_rule(rule_id))

    def update_rule(self, rule_id: int, payload: SpotReservationRuleUpdateRequest) -> SpotReservationRuleVO:
        self._require_rule(rule_id)
        if payload.startTime and payload.endTime and payload.startTime >= payload.endTime:
            raise AppException("startTime must be earlier than endTime")
        updates: dict[str, Any] = {}
        self._put_nullable(updates, "start_time", payload.startTime)
        self._put_nullable(updates, "end_time", payload.endTime)
        self._put_nullable(updates, "total_capacity", payload.totalCapacity)
        self._put_nullable(updates, "week_days", self._clean_text(payload.weekDays))
        self._put_nullable(updates, "advance_days", payload.advanceDays)
        self._put_nullable(updates, "status", payload.status)
        self._put_nullable(updates, "remark", self._clean_text(payload.remark))
        self._put_nullable(updates, "update_by", payload.updateBy)
        if not updates:
            raise AppException("No rule updates provided")
        self.repository.update_rule(rule_id, updates)
        return self._build_rule_vo(self._require_rule(rule_id))

    def update_rule_status(self, rule_id: int, payload: SpotReservationRuleStatusRequest) -> bool:
        self._require_rule(rule_id)
        self.repository.update_rule(
            rule_id,
            {"status": payload.status, "update_by": payload.updateBy},
        )
        return True

    def page_slots(
        self,
        page_num: int,
        page_size: int,
        scenic_area_id: int | None,
        spot_id: int | None,
        visit_date: date | None,
        start_date: date | None,
        end_date: date | None,
        status: int | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_slots(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_area_id=scenic_area_id,
            spot_id=spot_id,
            visit_date=visit_date,
            start_date=start_date,
            end_date=end_date,
            status=status,
        )
        return PageResultVO(total=total, records=[self._build_slot_vo(row, False).model_dump() for row in rows])

    def create_slot(self, payload: SpotReservationSlotCreateRequest) -> SpotReservationSlotVO:
        self._validate_slot_create(payload)
        existed = self.repository.get_slot_by_spot_date_time(
            payload.spotId,
            payload.visitDate,
            payload.startTime,
            payload.endTime,
        )
        if existed:
            raise AppException("Slot already exists for the same spot/date/time range")
        now = datetime.now()
        slot_id = self.repository.insert_slot(
            {
                "scenic_area_id": payload.scenicAreaId,
                "spot_id": payload.spotId,
                "rule_id": None,
                "visit_date": payload.visitDate,
                "start_time": payload.startTime,
                "end_time": payload.endTime,
                "total_capacity": payload.totalCapacity,
                "reserved_count": 0,
                "status": 1,
                "remark": self._clean_text(payload.remark),
                "create_by": payload.createBy,
                "create_time": now,
                "update_by": payload.createBy,
                "update_time": now,
            }
        )
        return self._build_slot_vo(self._require_slot(slot_id), False)

    def update_slot(self, slot_id: int, payload: SpotReservationSlotUpdateRequest) -> SpotReservationSlotVO:
        self._require_slot(slot_id)
        updates: dict[str, Any] = {}
        self._put_nullable(updates, "total_capacity", payload.totalCapacity)
        self._put_nullable(updates, "status", payload.status)
        self._put_nullable(updates, "remark", self._clean_text(payload.remark))
        self._put_nullable(updates, "update_by", payload.updateBy)
        if not updates:
            raise AppException("No slot updates provided")
        self.repository.update_slot(slot_id, updates)
        return self._build_slot_vo(self._require_slot(slot_id), False)

    def generate_slots(self, payload: SpotReservationSlotGenerateRequest | None) -> SpotReservationGenerateVO:
        request = payload or SpotReservationSlotGenerateRequest()
        days = request.days if request.days and request.days > 0 else 7
        rules = self.repository.list_enabled_rules_for_generate(request.scenicAreaId, request.spotId)
        generated_count = 0
        skip_count = 0
        today = date.today()
        for rule in rules:
            advance_days = int(rule.get("advance_days") or 7)
            target_days = min(days, advance_days if advance_days > 0 else days)
            weekday_set = self._parse_weekdays(rule.get("week_days"))
            for offset in range(target_days):
                visit_date = today + timedelta(days=offset)
                if weekday_set and visit_date.weekday() not in weekday_set:
                    skip_count += 1
                    continue
                existing = self.repository.get_slot_by_spot_date_time(
                    int(rule["spot_id"]),
                    visit_date,
                    rule.get("start_time"),
                    rule.get("end_time"),
                )
                if existing:
                    skip_count += 1
                    continue
                now = datetime.now()
                self.repository.insert_slot(
                    {
                        "scenic_area_id": int(rule["scenic_area_id"]),
                        "spot_id": int(rule["spot_id"]),
                        "rule_id": int(rule["id"]),
                        "visit_date": visit_date,
                        "start_time": rule.get("start_time"),
                        "end_time": rule.get("end_time"),
                        "total_capacity": int(rule.get("total_capacity") or 0),
                        "reserved_count": 0,
                        "status": int(rule.get("status") or 1),
                        "remark": self._clean_text(rule.get("remark")),
                        "create_by": rule.get("create_by"),
                        "create_time": now,
                        "update_by": rule.get("update_by"),
                        "update_time": now,
                    }
                )
                generated_count += 1
        return SpotReservationGenerateVO(generatedCount=generated_count, skipCount=skip_count)

    def list_available_slots(self, spot_id: int, visit_date: date) -> SpotReservationSlotsQueryVO:
        rows = self.repository.list_slots_by_spot_and_date(spot_id, visit_date)
        spot_name = rows[0].get("spot_name") if rows else None
        return SpotReservationSlotsQueryVO(
            spotId=spot_id,
            spotName=spot_name,
            visitDate=visit_date,
            slots=[self._build_slot_vo(row, True) for row in rows],
        )

    def create_order(self, payload: SpotReservationCreateRequest) -> SpotReservationOrderVO:
        self._validate_order_create(payload)
        client_request_id = self._clean_text(payload.clientRequestId) or f"backend-reservation-{uuid.uuid4()}"
        if client_request_id:
            existing = self.repository.get_order_by_client_request_id(client_request_id)
            if existing:
                return self._build_order_vo(existing)

        user = self._require_active_user(payload.userId)
        slot = self._require_slot(payload.slotId)
        spot = self._require_spot(int(slot["spot_id"]))
        self._validate_spot_reservation_enabled(spot)
        self._validate_advance_date(spot, slot["visit_date"])
        self._validate_min_advance_time(spot, slot)

        visitors = self._build_order_visitors(payload.visitors, user, slot)
        actual_visitor_count = len(visitors)
        if payload.visitorCount is not None and payload.visitorCount != actual_visitor_count:
            raise AppException("visitorCount does not match visitors payload")

        source_type = self._normalize_source_type(payload.sourceType)
        now = datetime.now()

        try:
            if not self.repository.increase_slot_reserved_count(payload.slotId, actual_visitor_count):
                raise AppException("No remaining capacity for the selected slot")

            order_id = self.repository.insert_order(
                {
                    "reservation_no": self._generate_reservation_no(),
                    "user_id": int(user["id"]),
                    "scenic_area_id": int(slot["scenic_area_id"]),
                    "spot_id": int(slot["spot_id"]),
                    "slot_id": int(slot["id"]),
                    "visit_date": slot["visit_date"],
                    "start_time": slot.get("start_time"),
                    "end_time": slot.get("end_time"),
                    "visitor_count": actual_visitor_count,
                    "contact_name": self._clean_text(payload.contactName) or user.get("real_name") or user.get("nickname"),
                    "contact_phone": self._clean_text(payload.contactPhone) or user.get("phone"),
                    "status": STATUS_CONFIRMED,
                    "source_type": source_type,
                    "agent_session_code": self._clean_text(payload.agentSessionCode),
                    "tenant_id": None,
                    "app_code": None,
                    "assistant_code": None,
                    "channel": None,
                    "end_user_id": None,
                    "request_context_json": None,
                    "client_request_id": client_request_id,
                    "remark": self._clean_text(payload.remark),
                    "cancel_reason": None,
                    "cancel_time": None,
                    "create_time": now,
                    "update_time": now,
                }
            )

            reservation_no = self._require_order(order_id)["reservation_no"]
            visitor_rows = [
                {
                    "order_id": order_id,
                    "reservation_no": reservation_no,
                    "user_id": int(user["id"]),
                    "scenic_area_id": int(slot["scenic_area_id"]),
                    "spot_id": int(slot["spot_id"]),
                    "slot_id": int(slot["id"]),
                    "visit_date": slot["visit_date"],
                    "real_name": item["real_name"],
                    "id_card_masked": item["id_card_masked"],
                    "id_card_hash": item["id_card_hash"],
                    "booker": 1 if item["booker"] else 0,
                    "status": STATUS_CONFIRMED,
                    "create_time": now,
                    "update_time": now,
                }
                for item in visitors
            ]
            self.repository.batch_insert_visitors(visitor_rows)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

        return self._build_order_vo(self._require_order(order_id))

    def page_my_orders(
        self,
        page_num: int,
        page_size: int,
        user_id: int,
        status: str | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_orders(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_area_id=None,
            spot_id=None,
            user_id=user_id,
            visit_date=None,
            status=self._clean_text(status),
            source_type=None,
            reservation_no=None,
        )
        return PageResultVO(total=total, records=[self._build_order_vo(row).model_dump() for row in rows])

    def page_admin_orders(
        self,
        page_num: int,
        page_size: int,
        scenic_area_id: int | None,
        spot_id: int | None,
        user_id: int | None,
        visit_date: date | None,
        status: str | None,
        source_type: str | None,
        reservation_no: str | None,
    ) -> PageResultVO:
        safe_page_num = page_num if page_num and page_num > 0 else 1
        safe_page_size = page_size if page_size and page_size > 0 else 10
        total, rows = self.repository.page_orders(
            offset=(safe_page_num - 1) * safe_page_size,
            limit=safe_page_size,
            scenic_area_id=scenic_area_id,
            spot_id=spot_id,
            user_id=user_id,
            visit_date=visit_date,
            status=self._clean_text(status),
            source_type=self._clean_text(source_type),
            reservation_no=self._clean_text(reservation_no),
        )
        return PageResultVO(total=total, records=[self._build_order_vo(row).model_dump() for row in rows])

    def cancel_order(self, reservation_no: str, payload: SpotReservationCancelRequest) -> bool:
        if not reservation_no.strip():
            raise AppException("reservationNo is required")
        order = self.repository.get_order_by_reservation_no(reservation_no.strip())
        if not order or int(order["user_id"]) != payload.userId:
            raise AppException("Reservation order does not exist")
        if order.get("status") not in {STATUS_PENDING, STATUS_CONFIRMED}:
            raise AppException("Current order status cannot be cancelled")
        try:
            if not self.repository.cancel_order(reservation_no.strip(), payload.userId, self._clean_text(payload.cancelReason)):
                raise AppException("Current order status cannot be cancelled")
            if not self.repository.decrease_slot_reserved_count(int(order["slot_id"]), int(order.get("visitor_count") or 0)):
                raise AppException("Failed to rollback reserved capacity")
            self.repository.cancel_visitors(reservation_no.strip())
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return True

    def enter_order(self, reservation_no: str) -> bool:
        if not reservation_no.strip():
            raise AppException("reservationNo is required")
        order = self.repository.get_order_by_reservation_no(reservation_no.strip())
        if not order:
            raise AppException("Reservation order does not exist")
        try:
            if not self.repository.enter_order(reservation_no.strip()):
                raise AppException("Current order status cannot be entered")
            self.repository.enter_visitors(reservation_no.strip())
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return True

    def get_admin_dashboard(
        self,
        scenic_area_id: int | None,
        statistic_date: date | None,
    ) -> ReservationDashboardVO:
        target_date = statistic_date or date.today()
        today_summary_row = self.repository.get_dashboard_order_summary(scenic_area_id, target_date)
        yesterday_summary_row = self.repository.get_dashboard_order_summary(scenic_area_id, target_date - timedelta(days=1))
        capacity_rows = self.repository.list_dashboard_capacity_spots(scenic_area_id, target_date)
        source_rows = self.repository.list_dashboard_source_distribution(scenic_area_id, target_date)
        status_rows = self.repository.list_dashboard_status_distribution(scenic_area_id, target_date)
        peak_rows = self.repository.list_dashboard_peak_times(scenic_area_id, target_date, 4)
        trend_rows = self.repository.list_dashboard_trend(scenic_area_id, target_date - timedelta(days=6), target_date)
        live_rows = self.repository.list_dashboard_live_orders(scenic_area_id, 10)

        today_order_count = int(today_summary_row.get("order_count") or 0)
        today_visitor_count = int(today_summary_row.get("visitor_count") or 0)
        yesterday_order_count = int(yesterday_summary_row.get("order_count") or 0)
        status_distribution = self._build_status_distribution(status_rows, today_order_count)
        capacity_spots = self._build_capacity_spots(capacity_rows)

        return ReservationDashboardVO(
            scenicAreas=[
                ReservationDashboardScenicAreaOptionVO(
                    id=int(row["id"]),
                    name=row.get("name"),
                )
                for row in self.repository.list_dashboard_scenic_areas()
            ],
            summary=self._build_dashboard_summary(
                today_order_count=today_order_count,
                today_visitor_count=today_visitor_count,
                yesterday_order_count=yesterday_order_count,
                capacity_spots=capacity_spots,
                status_distribution=status_distribution,
            ),
            capacityRanks=capacity_spots[:6],
            sourceDistribution=self._build_source_distribution(source_rows, today_order_count),
            heatSpots=self._build_heat_spots(capacity_spots),
            trend=self._build_dashboard_trend(trend_rows, target_date),
            statusDistribution=status_distribution,
            peakTimes=self._build_peak_times(peak_rows),
            hotSpotRanks=self._build_hot_spot_ranks(capacity_spots),
            warnings=self._build_dashboard_warnings(capacity_spots, status_distribution),
            liveActivities=self._build_live_activities(live_rows),
        )

    def _validate_rule_create(self, payload: SpotReservationRuleCreateRequest) -> None:
        if payload.scenicAreaId <= 0:
            raise AppException("scenicAreaId is required")
        if payload.spotId <= 0:
            raise AppException("spotId is required")
        if payload.startTime >= payload.endTime:
            raise AppException("startTime must be earlier than endTime")
        if payload.totalCapacity <= 0:
            raise AppException("totalCapacity must be positive")

    def _validate_slot_create(self, payload: SpotReservationSlotCreateRequest) -> None:
        if payload.scenicAreaId <= 0:
            raise AppException("scenicAreaId is required")
        if payload.spotId <= 0:
            raise AppException("spotId is required")
        if payload.startTime >= payload.endTime:
            raise AppException("startTime must be earlier than endTime")
        if payload.totalCapacity <= 0:
            raise AppException("totalCapacity must be positive")

    def _validate_order_create(self, payload: SpotReservationCreateRequest) -> None:
        if payload.userId <= 0:
            raise AppException("userId is required")
        if payload.slotId <= 0:
            raise AppException("slotId is required")
        if payload.visitorCount is not None and payload.visitorCount <= 0:
            raise AppException("visitorCount must be positive")

    def _require_rule(self, rule_id: int) -> dict[str, Any]:
        row = self.repository.get_rule_by_id(rule_id)
        if not row:
            raise AppException("Reservation rule does not exist")
        return row

    def _require_slot(self, slot_id: int) -> dict[str, Any]:
        row = self.repository.get_slot_by_id(slot_id)
        if not row:
            raise AppException("Reservation slot does not exist")
        return row

    def _require_spot(self, spot_id: int) -> dict[str, Any]:
        row = self.repository.get_spot_by_id(spot_id)
        if not row:
            raise AppException("Reservation spot does not exist")
        return row

    def _require_active_user(self, user_id: int) -> dict[str, Any]:
        row = self.repository.get_normal_user_by_id(user_id)
        if not row or int(row.get("status") or 0) != 1:
            raise AppException("User does not exist or is disabled")
        return row

    def _require_order(self, order_id: int) -> dict[str, Any]:
        row = self.repository.get_order_by_id(order_id)
        if not row:
            raise AppException("Reservation order does not exist")
        return row

    def _validate_spot_reservation_enabled(self, spot: dict[str, Any]) -> None:
        if int(spot.get("status") or 0) != 1 or int(spot.get("deleted") or 0) == 1:
            raise AppException("Spot is not available")
        if int(spot.get("reservation_enabled") or 0) != 1:
            raise AppException("Spot does not support reservation")

    def _validate_advance_date(self, spot: dict[str, Any], visit_date: date) -> None:
        if visit_date < date.today():
            raise AppException("visitDate cannot be in the past")
        advance_days = int(spot.get("advance_reservation_days") or 7)
        max_date = date.today() + timedelta(days=advance_days)
        if visit_date > max_date:
            raise AppException("visitDate exceeds advance reservation limit")

    def _validate_min_advance_time(self, spot: dict[str, Any], slot: dict[str, Any]) -> None:
        min_advance_minutes = int(spot.get("min_advance_minutes") or 0)
        start_time = self._normalize_time_value(slot.get("start_time"))
        visit_date = slot.get("visit_date")
        if visit_date == date.today() and isinstance(start_time, time):
            slot_start_at = datetime.combine(visit_date, start_time)
            if slot_start_at - timedelta(minutes=min_advance_minutes) < datetime.now():
                raise AppException("Current time is too close to slot start time")

    def _build_order_visitors(
        self,
        visitors: list[ReservationVisitorRequest] | None,
        user: dict[str, Any],
        slot: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if not visitors:
            user_real_name = self._clean_text(user.get("real_name"))
            user_id_card_masked = self._clean_text(user.get("id_card_masked"))
            user_id_card_hash = self._clean_text(user.get("id_card_hash"))
            if not user_real_name or not user_id_card_masked or not user_id_card_hash:
                raise AppException("Real-name verification is required before reservation")
            return [
                {
                    "real_name": user_real_name,
                    "id_card_masked": user_id_card_masked,
                    "id_card_hash": user_id_card_hash,
                    "booker": True,
                }
            ]

        prepared: list[dict[str, Any]] = []
        booker_count = 0
        seen_hashes: set[str] = set()
        for item in visitors:
            is_booker = bool(item.booker)
            if is_booker:
                booker_count += 1
            real_name = self._clean_text(item.realName)
            if not real_name:
                raise AppException("visitor realName is required")

            normalized_id = normalize_id_card_no(item.idCardNo)
            if is_booker and not normalized_id:
                normalized_id = None
                id_card_masked = self._clean_text(user.get("id_card_masked"))
                id_card_hash = self._clean_text(user.get("id_card_hash"))
                if not real_name:
                    real_name = self._clean_text(user.get("real_name"))
                if real_name != self._clean_text(user.get("real_name")) or not id_card_masked or not id_card_hash:
                    raise AppException("Booker must match current user's real-name information")
            else:
                if not normalized_id or not is_valid_id_card_no(normalized_id):
                    raise AppException("visitor idCardNo is invalid")
                id_card_masked = mask_id_card_no(normalized_id)
                id_card_hash = hash_id_card_no(normalized_id)

            if not id_card_hash:
                raise AppException("Failed to resolve visitor identity")
            if id_card_hash in seen_hashes:
                raise AppException("Duplicate visitor identity in one reservation")
            seen_hashes.add(id_card_hash)

            if self.repository.count_active_visitors_by_identity(id_card_hash, int(slot["spot_id"]), slot["visit_date"]) > 0:
                raise AppException("A visitor already has an active reservation for the same spot and date")

            prepared.append(
                {
                    "real_name": real_name,
                    "id_card_masked": id_card_masked,
                    "id_card_hash": id_card_hash,
                    "booker": is_booker,
                }
            )

        if booker_count != 1:
            raise AppException("Exactly one visitor must be marked as booker")
        return prepared

    def _parse_weekdays(self, week_days: str | None) -> set[int]:
        if not week_days or not week_days.strip():
            return set()
        result: set[int] = set()
        for item in week_days.split(","):
            text = item.strip()
            if not text:
                continue
            try:
                value = int(text)
            except ValueError:
                continue
            if 1 <= value <= 7:
                result.add(value - 1)
        return result

    def _normalize_source_type(self, value: str | None) -> str:
        text = self._clean_text(value)
        return text or SOURCE_FRONTEND

    def _build_dashboard_summary(
        self,
        *,
        today_order_count: int,
        today_visitor_count: int,
        yesterday_order_count: int,
        capacity_spots: list[ReservationDashboardCapacitySpotVO],
        status_distribution: list[ReservationDashboardStatusDistributionVO],
    ) -> ReservationDashboardSummaryVO:
        delta = today_order_count - yesterday_order_count
        order_compare_text = (
            "较昨日持平"
            if delta == 0
            else f"较昨日{'+' if delta > 0 else ''}{delta}"
        )
        top_capacity = capacity_spots[0] if capacity_spots else None
        capacity_usage_rate = 0.0
        capacity_hint = "暂无容量提示"
        if capacity_spots:
            total_capacity = sum(item.totalCapacity for item in capacity_spots)
            total_reserved = sum(item.reservedCount for item in capacity_spots)
            capacity_usage_rate = round((total_reserved * 100.0 / total_capacity), 1) if total_capacity else 0.0
            if top_capacity and top_capacity.usageRate >= 90:
                capacity_hint = f"{top_capacity.spotName or '重点景点'}接近满载"
            elif top_capacity and top_capacity.usageRate >= 75:
                capacity_hint = f"{top_capacity.spotName or '重点景点'}热度较高"
        cancel_item = next((item for item in status_distribution if item.status == STATUS_CANCELLED), None)
        cancel_rate = cancel_item.rate if cancel_item else 0.0
        cancel_hint = "取消率平稳"
        if cancel_rate >= 20:
            cancel_hint = "取消率明显偏高"
        elif cancel_rate >= 10:
            cancel_hint = "取消率高于近期均值"
        visitor_hint = "暂无客流提示"
        if top_capacity and top_capacity.spotName:
            visitor_hint = f"高峰景点：{top_capacity.spotName}"
        return ReservationDashboardSummaryVO(
            orderCount=today_order_count,
            orderCompareText=order_compare_text,
            visitorCount=today_visitor_count,
            visitorHint=visitor_hint,
            capacityUsageRate=capacity_usage_rate,
            capacityHint=capacity_hint,
            cancelRate=cancel_rate,
            cancelHint=cancel_hint,
        )

    def _build_capacity_spots(self, rows: list[dict[str, Any]]) -> list[ReservationDashboardCapacitySpotVO]:
        return [
            ReservationDashboardCapacitySpotVO(
                spotId=int(row["spot_id"]),
                spotName=row.get("spot_name"),
                totalCapacity=int(row.get("total_capacity") or 0),
                reservedCount=int(row.get("reserved_count") or 0),
                remainingCount=int(row.get("remaining_count") or 0),
                usageRate=float(row.get("usage_rate") or 0),
            )
            for row in rows
        ]

    def _build_source_distribution(
        self,
        rows: list[dict[str, Any]],
        total_order_count: int,
    ) -> list[ReservationDashboardSourceDistributionVO]:
        result: list[ReservationDashboardSourceDistributionVO] = []
        for row in rows:
            source_type = self._clean_text(row.get("source_type")) or SOURCE_FRONTEND
            order_count = int(row.get("order_count") or 0)
            rate = round((order_count * 100.0 / total_order_count), 1) if total_order_count else 0.0
            result.append(
                ReservationDashboardSourceDistributionVO(
                    sourceType=source_type,
                    sourceName=SOURCE_NAME_MAP.get(source_type, source_type),
                    rate=rate,
                    orderCount=order_count,
                )
            )
        return result

    def _build_status_distribution(
        self,
        rows: list[dict[str, Any]],
        total_order_count: int,
    ) -> list[ReservationDashboardStatusDistributionVO]:
        result: list[ReservationDashboardStatusDistributionVO] = []
        for row in rows:
            status = self._clean_text(row.get("status"))
            if not status:
                continue
            order_count = int(row.get("order_count") or 0)
            rate = round((order_count * 100.0 / total_order_count), 1) if total_order_count else 0.0
            result.append(
                ReservationDashboardStatusDistributionVO(
                    status=status,
                    statusName=STATUS_NAME_MAP.get(status, status),
                    rate=rate,
                    color=STATUS_COLOR_MAP.get(status),
                    orderCount=order_count,
                )
            )
        return result

    def _build_heat_spots(
        self,
        capacity_spots: list[ReservationDashboardCapacitySpotVO],
    ) -> list[ReservationDashboardHeatSpotVO]:
        return [
            ReservationDashboardHeatSpotVO(
                spotId=item.spotId,
                spotName=item.spotName,
                x=None,
                y=None,
                level=self._rate_to_level(item.usageRate),
                totalCapacity=item.totalCapacity,
                reservedCount=item.reservedCount,
                remainingCount=item.remainingCount,
                usageRate=item.usageRate,
            )
            for item in capacity_spots[:6]
        ]

    def _build_dashboard_trend(
        self,
        rows: list[dict[str, Any]],
        target_date: date,
    ) -> list[ReservationDashboardTrendVO]:
        row_map = {row["visit_date"]: row for row in rows if row.get("visit_date")}
        result: list[ReservationDashboardTrendVO] = []
        for offset in range(6, -1, -1):
            current_date = target_date - timedelta(days=offset)
            row = row_map.get(current_date, {})
            result.append(
                ReservationDashboardTrendVO(
                    date=current_date,
                    label=current_date.strftime("%m-%d"),
                    orderCount=int(row.get("order_count") or 0),
                    visitorCount=int(row.get("visitor_count") or 0),
                )
            )
        return result

    def _build_peak_times(self, rows: list[dict[str, Any]]) -> list[ReservationDashboardPeakTimeVO]:
        result: list[ReservationDashboardPeakTimeVO] = []
        for row in rows:
            start_time = self._normalize_time_value(row.get("start_time"))
            end_time = self._normalize_time_value(row.get("end_time"))
            visitor_count = int(row.get("visitor_count") or 0)
            level = "normal"
            if visitor_count >= 200:
                level = "danger"
            elif visitor_count >= 100:
                level = "warning"
            result.append(
                ReservationDashboardPeakTimeVO(
                    startTime=start_time,
                    endTime=end_time,
                    timeRange=self._format_time_range(start_time, end_time),
                    visitorCount=visitor_count,
                    note="高峰候选时段" if visitor_count > 0 else "暂无预约",
                    level=level,
                )
            )
        return result

    def _build_hot_spot_ranks(
        self,
        capacity_spots: list[ReservationDashboardCapacitySpotVO],
    ) -> list[ReservationDashboardHotSpotRankVO]:
        return [
            ReservationDashboardHotSpotRankVO(
                spotId=item.spotId,
                spotName=item.spotName,
                orderCount=item.reservedCount,
                usageRate=item.usageRate,
                remainingCount=item.remainingCount,
                level=self._rate_to_level(item.usageRate),
                note="容量紧张" if item.usageRate >= 80 else "库存稳定",
            )
            for item in capacity_spots[:5]
        ]

    def _build_dashboard_warnings(
        self,
        capacity_spots: list[ReservationDashboardCapacitySpotVO],
        status_distribution: list[ReservationDashboardStatusDistributionVO],
    ) -> list[ReservationDashboardWarningVO]:
        warnings: list[ReservationDashboardWarningVO] = []
        for item in capacity_spots:
            if item.usageRate >= 85:
                warnings.append(
                    ReservationDashboardWarningVO(
                        title=f"{item.spotName or '景点'}容量紧张",
                        level="danger" if item.usageRate >= 95 else "warning",
                        tag="紧张" if item.usageRate >= 95 else "预警",
                        description=f"当前已占用 {item.reservedCount} / {item.totalCapacity}，剩余 {item.remainingCount}。",
                    )
                )
        cancel_item = next((item for item in status_distribution if item.status == STATUS_CANCELLED), None)
        if cancel_item and cancel_item.rate >= 10:
            warnings.append(
                ReservationDashboardWarningVO(
                    title=f"取消率偏高 {cancel_item.rate:.1f}%",
                    level="danger" if cancel_item.rate >= 20 else "warning",
                    tag="异常",
                    description="建议排查天气、时段分布和集中取消来源。",
                )
            )
        return warnings[:5]

    def _build_live_activities(self, rows: list[dict[str, Any]]) -> list[ReservationDashboardLiveActivityVO]:
        activities: list[ReservationDashboardLiveActivityVO] = []
        for row in rows[:10]:
            order = self._build_order_vo(row)
            cancelled = order.status == STATUS_CANCELLED and order.cancelTime is not None
            action = "取消" if cancelled else "预约"
            event_time = order.cancelTime if cancelled else order.createTime
            activities.append(
                ReservationDashboardLiveActivityVO(
                    title=f"{order.contactName or order.nickname or '游客'} {action} {order.spotName or '景点'}",
                    timeText=event_time.strftime("%m-%d %H:%M") if event_time else "刚刚",
                    description=(
                        f"来源：{SOURCE_NAME_MAP.get(order.sourceType or SOURCE_FRONTEND, order.sourceType or SOURCE_FRONTEND)}，"
                        f"{self._format_time_range(order.startTime, order.endTime)}"
                    ),
                )
            )
        return activities

    def _rate_to_level(self, rate: float) -> str:
        if rate >= 90:
            return "danger"
        if rate >= 75:
            return "warning"
        return "normal"

    def _format_time_range(self, start_time: time | None, end_time: time | None) -> str:
        if start_time is None or end_time is None:
            return "-"
        return f"{start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')}"

    def _generate_reservation_no(self) -> str:
        return "R" + datetime.now().strftime("%Y%m%d%H%M%S") + secrets.token_hex(3).upper()

    def _clean_text(self, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text if text else None

    def _resolve_spot_match_type(self, spot_name: str, keyword: str) -> str:
        if spot_name == keyword:
            return "EXACT"
        if keyword in spot_name:
            return "CONTAINS"
        return "FUZZY"

    def _calculate_spot_confidence(self, spot_name: str, keyword: str) -> float:
        if not spot_name or not keyword:
            return 0.0
        if spot_name == keyword:
            return 1.0
        if keyword in spot_name:
            return round(min(0.95, len(keyword) / max(len(spot_name), 1) + 0.4), 2)
        common_chars = set(spot_name) & set(keyword)
        return round(min(0.75, len(common_chars) / max(len(set(keyword)), 1)), 2)

    def _calculate_slot_distance_seconds(self, slot: SpotReservationSlotVO, target_time: time) -> int:
        if slot.startTime is None:
            return 24 * 60 * 60
        start_dt = datetime.combine(date.today(), slot.startTime)
        target_dt = datetime.combine(date.today(), target_time)
        return int(abs((start_dt - target_dt).total_seconds()))

    def _build_slot_match_reply(
        self,
        spot_name: str | None,
        slot: SpotReservationSlotVO,
        visitor_count: int,
        exact: bool,
        target_time: time | None,
    ) -> str:
        time_range = self._format_time_range(slot.startTime, slot.endTime)
        if exact:
            return f"已匹配到{spot_name or '该景点'}{time_range}的可预约时段，可满足{visitor_count}人预约。"
        if target_time is not None:
            return f"目标时间附近可预约时段为{time_range}，可满足{visitor_count}人预约。"
        return f"当前首个可预约时段为{time_range}，可满足{visitor_count}人预约。"

    def _build_recommend_slots_reply(self, slots: list[SpotReservationSlotVO], visitor_count: int) -> str:
        if not slots:
            return f"暂未找到满足{visitor_count}人的可预约时段。"
        first = slots[0]
        return (
            f"为你找到{len(slots)}个可预约时段，最近可选为"
            f"{first.visitDate} {self._format_time_range(first.startTime, first.endTime)}。"
        )

    def _put_nullable(self, target: dict[str, Any], key: str, value: Any) -> None:
        if value is not None:
            target[key] = value

    def _build_rule_vo(self, row: dict[str, Any]) -> SpotReservationRuleVO:
        return SpotReservationRuleVO(
            id=int(row["id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            spotId=int(row["spot_id"]),
            spotName=row.get("spot_name"),
            startTime=self._normalize_time_value(row.get("start_time")),
            endTime=self._normalize_time_value(row.get("end_time")),
            totalCapacity=row.get("total_capacity"),
            weekDays=row.get("week_days"),
            advanceDays=row.get("advance_days"),
            status=row.get("status"),
            remark=row.get("remark"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_slot_vo(self, row: dict[str, Any], check_reservation_rule: bool) -> SpotReservationSlotVO:
        total_capacity = int(row.get("total_capacity") or 0)
        reserved_count = int(row.get("reserved_count") or 0)
        available = row.get("status") == 1 and reserved_count < total_capacity
        start_time = self._normalize_time_value(row.get("start_time"))
        end_time = self._normalize_time_value(row.get("end_time"))
        if check_reservation_rule:
            advance_days = int(row.get("advance_reservation_days") or 7)
            min_advance_minutes = int(row.get("min_advance_minutes") or 0)
            now = datetime.now()
            latest_allowed_date = date.today() + timedelta(days=advance_days)
            if row.get("visit_date") is not None and row.get("visit_date") > latest_allowed_date:
                available = False
            if row.get("visit_date") == date.today() and isinstance(start_time, time):
                slot_start_at = datetime.combine(row["visit_date"], start_time)
                if slot_start_at - timedelta(minutes=min_advance_minutes) < now:
                    available = False
            if row.get("reservation_enabled") == 0 or row.get("spot_status") == 0 or row.get("spot_deleted") == 1:
                available = False
        return SpotReservationSlotVO(
            id=int(row["id"]),
            slotId=int(row["id"]),
            scenicAreaId=int(row["scenic_area_id"]),
            scenicName=row.get("scenic_name"),
            spotId=int(row["spot_id"]),
            spotName=row.get("spot_name"),
            ruleId=int(row["rule_id"]) if row.get("rule_id") is not None else None,
            visitDate=row.get("visit_date"),
            startTime=start_time,
            endTime=end_time,
            totalCapacity=total_capacity,
            reservedCount=reserved_count,
            remainingCount=max(total_capacity - reserved_count, 0),
            available=available,
            status=row.get("status"),
            remark=row.get("remark"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _build_order_vo(self, row: dict[str, Any]) -> SpotReservationOrderVO:
        user = self.repository.get_normal_user_by_id(int(row["user_id"])) if row.get("user_id") is not None else None
        area = (
            self.repository.get_scenic_area_by_id(int(row["scenic_area_id"]))
            if row.get("scenic_area_id") is not None
            else None
        )
        spot = self.repository.get_spot_by_id(int(row["spot_id"])) if row.get("spot_id") is not None else None
        visitors = [
            ReservationVisitorVO(
                realName=item.get("real_name"),
                idCardMasked=item.get("id_card_masked"),
                booker=bool(item.get("booker")),
                status=item.get("status"),
            )
            for item in self.repository.list_visitors_by_reservation_no(str(row["reservation_no"]))
        ]
        return SpotReservationOrderVO(
            id=int(row["id"]),
            reservationNo=str(row["reservation_no"]),
            userId=int(row["user_id"]),
            nickname=user.get("nickname") if user else None,
            scenicAreaId=int(row["scenic_area_id"]) if row.get("scenic_area_id") is not None else None,
            scenicName=area.get("scenic_name") if area else None,
            spotId=int(row["spot_id"]) if row.get("spot_id") is not None else None,
            spotName=spot.get("spot_name") if spot else None,
            slotId=int(row["slot_id"]) if row.get("slot_id") is not None else None,
            visitDate=row.get("visit_date"),
            startTime=self._normalize_time_value(row.get("start_time")),
            endTime=self._normalize_time_value(row.get("end_time")),
            visitorCount=int(row.get("visitor_count") or 0),
            visitors=visitors,
            contactName=row.get("contact_name"),
            contactPhone=row.get("contact_phone"),
            status=row.get("status"),
            sourceType=row.get("source_type"),
            agentSessionCode=row.get("agent_session_code"),
            tenantId=row.get("tenant_id"),
            appCode=row.get("app_code"),
            assistantCode=row.get("assistant_code"),
            channel=row.get("channel"),
            endUserId=row.get("end_user_id"),
            requestContextJson=row.get("request_context_json"),
            clientRequestId=row.get("client_request_id"),
            remark=row.get("remark"),
            cancelReason=row.get("cancel_reason"),
            cancelTime=row.get("cancel_time"),
            createTime=row.get("create_time"),
            updateTime=row.get("update_time"),
        )

    def _normalize_time_value(self, value: Any) -> time | None:
        if value is None:
            return None
        if isinstance(value, time):
            return value
        if isinstance(value, timedelta):
            total_seconds = int(value.total_seconds()) % (24 * 3600)
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            return time(hour=hours, minute=minutes, second=seconds)
        return value
