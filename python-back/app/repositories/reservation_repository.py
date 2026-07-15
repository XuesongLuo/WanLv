from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class ReservationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_reservation_enabled_spots(
        self,
        scenic_area_id: int | None,
        keyword: str | None,
    ) -> list[dict[str, Any]]:
        filters = [
            "ss.reservation_enabled = 1",
            "ss.status = 1",
            "ss.deleted = 0",
        ]
        params: dict[str, Any] = {}
        if scenic_area_id is not None:
            filters.append("ss.scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if keyword:
            filters.append("ss.spot_name like :keyword")
            params["keyword"] = f"%{keyword}%"
        rows = self.session.execute(
            text(
                f"""
                select ss.id as spot_id,
                       ss.scenic_area_id,
                       sa.scenic_name,
                       ss.spot_name,
                       ss.short_intro,
                       ss.reservation_enabled,
                       ss.reservation_notice,
                       ss.advance_reservation_days,
                       ss.min_advance_minutes
                from scenic_spot ss
                left join scenic_area sa on sa.id = ss.scenic_area_id
                where {" and ".join(filters)}
                order by ss.recommended_level desc, ss.sort_no asc, ss.id asc
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def page_rules(
        self,
        *,
        offset: int,
        limit: int,
        scenic_area_id: int | None,
        spot_id: int | None,
        status: int | None,
    ) -> tuple[int, list[dict[str, Any]]]:
        filters = ["1 = 1"]
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if scenic_area_id is not None:
            filters.append("r.scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if spot_id is not None:
            filters.append("r.spot_id = :spot_id")
            params["spot_id"] = spot_id
        if status is not None:
            filters.append("r.status = :status")
            params["status"] = status
        where_clause = " and ".join(filters)
        total = self.session.execute(
            text(
                f"""
                select count(*)
                from spot_reservation_rule r
                where {where_clause}
                """
            ),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select r.*,
                       s.spot_name
                from spot_reservation_rule r
                left join scenic_spot s on s.id = r.spot_id
                where {where_clause}
                order by r.id desc
                limit :limit offset :offset
                """
            ),
            params,
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def get_rule_by_id(self, rule_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select r.*,
                       s.spot_name
                from spot_reservation_rule r
                left join scenic_spot s on s.id = r.spot_id
                where r.id = :rule_id
                limit 1
                """
            ),
            {"rule_id": rule_id},
        ).mappings().first()
        return dict(row) if row else None

    def insert_rule(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into spot_reservation_rule (
                    scenic_area_id, spot_id, start_time, end_time, total_capacity, week_days,
                    advance_days, status, remark, create_by, create_time, update_by, update_time
                ) values (
                    :scenic_area_id, :spot_id, :start_time, :end_time, :total_capacity, :week_days,
                    :advance_days, :status, :remark, :create_by, :create_time, :update_by, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_rule(self, rule_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update spot_reservation_rule
                set {", ".join(assignments)}
                where id = :id
                """
            ),
            {**updates, "id": rule_id},
        )
        self.session.commit()

    def list_enabled_rules_for_generate(
        self,
        scenic_area_id: int | None,
        spot_id: int | None,
    ) -> list[dict[str, Any]]:
        filters = [
            "r.status = 1",
            "s.status = 1",
            "s.deleted = 0",
            "s.reservation_enabled = 1",
        ]
        params: dict[str, Any] = {}
        if scenic_area_id is not None:
            filters.append("r.scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if spot_id is not None:
            filters.append("r.spot_id = :spot_id")
            params["spot_id"] = spot_id
        rows = self.session.execute(
            text(
                f"""
                select r.*
                from spot_reservation_rule r
                inner join scenic_spot s on s.id = r.spot_id
                where {" and ".join(filters)}
                order by r.spot_id asc, r.start_time asc
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def page_slots(
        self,
        *,
        offset: int,
        limit: int,
        scenic_area_id: int | None,
        spot_id: int | None,
        visit_date: Any,
        start_date: Any,
        end_date: Any,
        status: int | None,
    ) -> tuple[int, list[dict[str, Any]]]:
        filters = ["1 = 1"]
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if scenic_area_id is not None:
            filters.append("sl.scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if spot_id is not None:
            filters.append("sl.spot_id = :spot_id")
            params["spot_id"] = spot_id
        if visit_date is not None:
            filters.append("sl.visit_date = :visit_date")
            params["visit_date"] = visit_date
        if start_date is not None:
            filters.append("sl.visit_date >= :start_date")
            params["start_date"] = start_date
        if end_date is not None:
            filters.append("sl.visit_date <= :end_date")
            params["end_date"] = end_date
        if status is not None:
            filters.append("sl.status = :status")
            params["status"] = status
        where_clause = " and ".join(filters)
        total = self.session.execute(
            text(
                f"""
                select count(*)
                from spot_reservation_slot sl
                where {where_clause}
                """
            ),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select sl.*,
                       sa.scenic_name,
                       ss.spot_name
                from spot_reservation_slot sl
                left join scenic_area sa on sa.id = sl.scenic_area_id
                left join scenic_spot ss on ss.id = sl.spot_id
                where {where_clause}
                order by sl.visit_date desc, sl.start_time asc, sl.id desc
                limit :limit offset :offset
                """
            ),
            params,
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def get_slot_by_id(self, slot_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select sl.*,
                       sa.scenic_name,
                       ss.spot_name
                from spot_reservation_slot sl
                left join scenic_area sa on sa.id = sl.scenic_area_id
                left join scenic_spot ss on ss.id = sl.spot_id
                where sl.id = :slot_id
                limit 1
                """
            ),
            {"slot_id": slot_id},
        ).mappings().first()
        return dict(row) if row else None

    def get_slot_by_spot_date_time(
        self,
        spot_id: int,
        visit_date: Any,
        start_time: Any,
        end_time: Any,
    ) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from spot_reservation_slot
                where spot_id = :spot_id
                  and visit_date = :visit_date
                  and start_time = :start_time
                  and end_time = :end_time
                limit 1
                """
            ),
            {
                "spot_id": spot_id,
                "visit_date": visit_date,
                "start_time": start_time,
                "end_time": end_time,
            },
        ).mappings().first()
        return dict(row) if row else None

    def list_slots_by_spot_and_date(self, spot_id: int, visit_date: Any) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select sl.*,
                       sa.scenic_name,
                       ss.spot_name,
                       ss.advance_reservation_days,
                       ss.min_advance_minutes,
                       ss.status as spot_status,
                       ss.deleted as spot_deleted,
                       ss.reservation_enabled
                from spot_reservation_slot sl
                left join scenic_area sa on sa.id = sl.scenic_area_id
                left join scenic_spot ss on ss.id = sl.spot_id
                where sl.spot_id = :spot_id
                  and sl.visit_date = :visit_date
                order by sl.start_time asc, sl.id asc
                """
            ),
            {"spot_id": spot_id, "visit_date": visit_date},
        ).mappings().all()
        return [dict(row) for row in rows]

    def insert_slot(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into spot_reservation_slot (
                    scenic_area_id, spot_id, rule_id, visit_date, start_time, end_time,
                    total_capacity, reserved_count, status, remark, create_by, create_time, update_by, update_time
                ) values (
                    :scenic_area_id, :spot_id, :rule_id, :visit_date, :start_time, :end_time,
                    :total_capacity, :reserved_count, :status, :remark, :create_by, :create_time, :update_by, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_slot(self, slot_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update spot_reservation_slot
                set {", ".join(assignments)}
                where id = :id
                """
            ),
            {**updates, "id": slot_id},
        )
        self.session.commit()

    def get_normal_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from sys_normal_user
                where id = :user_id
                  and deleted = 0
                limit 1
                """
            ),
            {"user_id": user_id},
        ).mappings().first()
        return dict(row) if row else None

    def get_spot_by_id(self, spot_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from scenic_spot
                where id = :spot_id
                  and deleted = 0
                limit 1
                """
            ),
            {"spot_id": spot_id},
        ).mappings().first()
        return dict(row) if row else None

    def get_order_by_id(self, order_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from spot_reservation_order
                where id = :order_id
                limit 1
                """
            ),
            {"order_id": order_id},
        ).mappings().first()
        return dict(row) if row else None

    def get_order_by_reservation_no(self, reservation_no: str) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from spot_reservation_order
                where reservation_no = :reservation_no
                limit 1
                """
            ),
            {"reservation_no": reservation_no},
        ).mappings().first()
        return dict(row) if row else None

    def get_order_by_client_request_id(self, client_request_id: str) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from spot_reservation_order
                where client_request_id = :client_request_id
                limit 1
                """
            ),
            {"client_request_id": client_request_id},
        ).mappings().first()
        return dict(row) if row else None

    def page_orders(
        self,
        *,
        offset: int,
        limit: int,
        scenic_area_id: int | None,
        spot_id: int | None,
        user_id: int | None,
        visit_date: Any,
        status: str | None,
        source_type: str | None,
        reservation_no: str | None,
    ) -> tuple[int, list[dict[str, Any]]]:
        filters = ["1 = 1"]
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if spot_id is not None:
            filters.append("spot_id = :spot_id")
            params["spot_id"] = spot_id
        if user_id is not None:
            filters.append("user_id = :user_id")
            params["user_id"] = user_id
        if visit_date is not None:
            filters.append("visit_date = :visit_date")
            params["visit_date"] = visit_date
        if status:
            filters.append("status = :status")
            params["status"] = status
        if source_type:
            filters.append("source_type = :source_type")
            params["source_type"] = source_type
        if reservation_no:
            filters.append("reservation_no = :reservation_no")
            params["reservation_no"] = reservation_no
        where_clause = " and ".join(filters)
        total = self.session.execute(
            text(
                f"""
                select count(*)
                from spot_reservation_order
                where {where_clause}
                """
            ),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select *
                from spot_reservation_order
                where {where_clause}
                order by create_time desc, id desc
                limit :limit offset :offset
                """
            ),
            params,
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def insert_order(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into spot_reservation_order (
                    reservation_no, user_id, scenic_area_id, spot_id, slot_id, visit_date,
                    start_time, end_time, visitor_count, contact_name, contact_phone, status,
                    source_type, agent_session_code, tenant_id, app_code, assistant_code, channel,
                    end_user_id, request_context_json, client_request_id, remark, cancel_reason,
                    cancel_time, create_time, update_time
                ) values (
                    :reservation_no, :user_id, :scenic_area_id, :spot_id, :slot_id, :visit_date,
                    :start_time, :end_time, :visitor_count, :contact_name, :contact_phone, :status,
                    :source_type, :agent_session_code, :tenant_id, :app_code, :assistant_code, :channel,
                    :end_user_id, :request_context_json, :client_request_id, :remark, :cancel_reason,
                    :cancel_time, :create_time, :update_time
                )
                """
            ),
            payload,
        )
        return int(result.lastrowid)

    def list_visitors_by_reservation_no(self, reservation_no: str) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select *
                from spot_reservation_visitor
                where reservation_no = :reservation_no
                order by booker desc, id asc
                """
            ),
            {"reservation_no": reservation_no},
        ).mappings().all()
        return [dict(row) for row in rows]

    def count_active_visitors_by_identity(self, id_card_hash: str, spot_id: int, visit_date: Any) -> int:
        total = self.session.execute(
            text(
                """
                select count(*)
                from spot_reservation_visitor
                where id_card_hash = :id_card_hash
                  and spot_id = :spot_id
                  and visit_date = :visit_date
                  and status in ('PENDING', 'CONFIRMED')
                """
            ),
            {"id_card_hash": id_card_hash, "spot_id": spot_id, "visit_date": visit_date},
        ).scalar_one()
        return int(total)

    def batch_insert_visitors(self, visitors: list[dict[str, Any]]) -> None:
        if not visitors:
            return
        self.session.execute(
            text(
                """
                insert into spot_reservation_visitor (
                    order_id, reservation_no, user_id, scenic_area_id, spot_id, slot_id,
                    visit_date, real_name, id_card_masked, id_card_hash, booker, status,
                    create_time, update_time
                ) values (
                    :order_id, :reservation_no, :user_id, :scenic_area_id, :spot_id, :slot_id,
                    :visit_date, :real_name, :id_card_masked, :id_card_hash, :booker, :status,
                    :create_time, :update_time
                )
                """
            ),
            visitors,
        )

    def increase_slot_reserved_count(self, slot_id: int, visitor_count: int) -> bool:
        result = self.session.execute(
            text(
                """
                update spot_reservation_slot
                set reserved_count = reserved_count + :visitor_count,
                    update_time = now()
                where id = :slot_id
                  and status = 1
                  and total_capacity - reserved_count >= :visitor_count
                """
            ),
            {"slot_id": slot_id, "visitor_count": visitor_count},
        )
        return result.rowcount == 1

    def decrease_slot_reserved_count(self, slot_id: int, visitor_count: int) -> bool:
        result = self.session.execute(
            text(
                """
                update spot_reservation_slot
                set reserved_count = greatest(reserved_count - :visitor_count, 0),
                    update_time = now()
                where id = :slot_id
                """
            ),
            {"slot_id": slot_id, "visitor_count": visitor_count},
        )
        return result.rowcount == 1

    def cancel_order(self, reservation_no: str, user_id: int, cancel_reason: str | None) -> bool:
        result = self.session.execute(
            text(
                """
                update spot_reservation_order
                set status = 'CANCELLED',
                    cancel_reason = :cancel_reason,
                    cancel_time = now(),
                    update_time = now()
                where reservation_no = :reservation_no
                  and user_id = :user_id
                  and status in ('PENDING', 'CONFIRMED')
                """
            ),
            {
                "reservation_no": reservation_no,
                "user_id": user_id,
                "cancel_reason": cancel_reason,
            },
        )
        return result.rowcount == 1

    def cancel_visitors(self, reservation_no: str) -> None:
        self.session.execute(
            text(
                """
                update spot_reservation_visitor
                set status = 'CANCELLED',
                    update_time = now()
                where reservation_no = :reservation_no
                  and status in ('PENDING', 'CONFIRMED')
                """
            ),
            {"reservation_no": reservation_no},
        )

    def enter_order(self, reservation_no: str) -> bool:
        result = self.session.execute(
            text(
                """
                update spot_reservation_order
                set status = 'ENTERED',
                    update_time = now()
                where reservation_no = :reservation_no
                  and status = 'CONFIRMED'
                  and visit_date = curdate()
                  and end_time >= curtime()
                """
            ),
            {"reservation_no": reservation_no},
        )
        return result.rowcount == 1

    def enter_visitors(self, reservation_no: str) -> None:
        self.session.execute(
            text(
                """
                update spot_reservation_visitor
                set status = 'ENTERED',
                    update_time = now()
                where reservation_no = :reservation_no
                  and status = 'CONFIRMED'
                """
            ),
            {"reservation_no": reservation_no},
        )

    def get_scenic_area_by_id(self, scenic_area_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from scenic_area
                where id = :scenic_area_id
                limit 1
                """
            ),
            {"scenic_area_id": scenic_area_id},
        ).mappings().first()
        return dict(row) if row else None

    def list_dashboard_scenic_areas(self) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select id,
                       scenic_name as name
                from scenic_area
                order by id asc
                """
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    def get_dashboard_order_summary(self, scenic_area_id: int | None, statistic_date: Any) -> dict[str, Any]:
        filters = ["visit_date = :statistic_date"]
        params: dict[str, Any] = {"statistic_date": statistic_date}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        row = self.session.execute(
            text(
                f"""
                select count(*) as order_count,
                       coalesce(sum(visitor_count), 0) as visitor_count
                from spot_reservation_order
                where {" and ".join(filters)}
                """
            ),
            params,
        ).mappings().first()
        return dict(row) if row else {"order_count": 0, "visitor_count": 0}

    def list_dashboard_capacity_spots(
        self,
        scenic_area_id: int | None,
        statistic_date: Any,
    ) -> list[dict[str, Any]]:
        filters = ["sl.visit_date = :statistic_date"]
        params: dict[str, Any] = {"statistic_date": statistic_date}
        if scenic_area_id is not None:
            filters.append("sl.scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        rows = self.session.execute(
            text(
                f"""
                select sl.spot_id,
                       ss.spot_name,
                       coalesce(sum(sl.total_capacity), 0) as total_capacity,
                       coalesce(sum(sl.reserved_count), 0) as reserved_count,
                       greatest(coalesce(sum(sl.total_capacity), 0) - coalesce(sum(sl.reserved_count), 0), 0) as remaining_count,
                       case
                           when coalesce(sum(sl.total_capacity), 0) = 0 then 0
                           else round(coalesce(sum(sl.reserved_count), 0) * 100.0 / sum(sl.total_capacity), 1)
                       end as usage_rate
                from spot_reservation_slot sl
                left join scenic_spot ss on ss.id = sl.spot_id
                where {" and ".join(filters)}
                group by sl.spot_id, ss.spot_name
                order by usage_rate desc, reserved_count desc, sl.spot_id asc
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_dashboard_source_distribution(
        self,
        scenic_area_id: int | None,
        statistic_date: Any,
    ) -> list[dict[str, Any]]:
        filters = ["visit_date = :statistic_date"]
        params: dict[str, Any] = {"statistic_date": statistic_date}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        rows = self.session.execute(
            text(
                f"""
                select coalesce(source_type, 'FRONTEND') as source_type,
                       count(*) as order_count
                from spot_reservation_order
                where {" and ".join(filters)}
                group by coalesce(source_type, 'FRONTEND')
                order by order_count desc, source_type asc
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_dashboard_status_distribution(
        self,
        scenic_area_id: int | None,
        statistic_date: Any,
    ) -> list[dict[str, Any]]:
        filters = ["visit_date = :statistic_date"]
        params: dict[str, Any] = {"statistic_date": statistic_date}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        rows = self.session.execute(
            text(
                f"""
                select status,
                       count(*) as order_count
                from spot_reservation_order
                where {" and ".join(filters)}
                group by status
                order by order_count desc, status asc
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_dashboard_peak_times(
        self,
        scenic_area_id: int | None,
        statistic_date: Any,
        limit: int,
    ) -> list[dict[str, Any]]:
        filters = ["visit_date = :statistic_date"]
        params: dict[str, Any] = {"statistic_date": statistic_date, "limit": limit}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        rows = self.session.execute(
            text(
                f"""
                select start_time,
                       end_time,
                       coalesce(sum(reserved_count), 0) as visitor_count
                from spot_reservation_slot
                where {" and ".join(filters)}
                group by start_time, end_time
                order by visitor_count desc, start_time asc
                limit :limit
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_dashboard_trend(
        self,
        scenic_area_id: int | None,
        start_date: Any,
        end_date: Any,
    ) -> list[dict[str, Any]]:
        filters = [
            "visit_date >= :start_date",
            "visit_date <= :end_date",
        ]
        params: dict[str, Any] = {"start_date": start_date, "end_date": end_date}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        rows = self.session.execute(
            text(
                f"""
                select visit_date,
                       count(*) as order_count,
                       coalesce(sum(visitor_count), 0) as visitor_count
                from spot_reservation_order
                where {" and ".join(filters)}
                group by visit_date
                order by visit_date asc
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_dashboard_live_orders(self, scenic_area_id: int | None, limit: int) -> list[dict[str, Any]]:
        filters = ["1 = 1"]
        params: dict[str, Any] = {"limit": limit}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        rows = self.session.execute(
            text(
                f"""
                select *
                from spot_reservation_order
                where {" and ".join(filters)}
                order by coalesce(cancel_time, create_time) desc, id desc
                limit :limit
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]
