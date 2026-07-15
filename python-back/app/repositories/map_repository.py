from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class MapRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def page_scenic_areas(
        self,
        *,
        offset: int,
        limit: int,
        scenic_name: str | None,
        status: int | None,
    ) -> tuple[int, list[dict[str, Any]]]:
        filters = ["deleted = 0"]
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if scenic_name:
            filters.append("scenic_name like :scenic_name")
            params["scenic_name"] = f"%{scenic_name}%"
        if status is not None:
            filters.append("status = :status")
            params["status"] = status
        where_clause = " and ".join(filters)
        total = self.session.execute(
            text(f"select count(*) from scenic_area where {where_clause}"),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select *
                from scenic_area
                where {where_clause}
                order by create_time desc, id desc
                limit :limit offset :offset
                """
            ),
            params,
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def insert_scenic_area(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into scenic_area (
                    scenic_name, scenic_code, province, city, district, address, longitude, latitude,
                    description, opening_hours, contact_phone, cover_image_url, map_base_image_url,
                    map_center_lng, map_center_lat, default_zoom, min_zoom, max_zoom, map_bounds_json,
                    status, deleted, create_by, create_time, update_by, update_time
                ) values (
                    :scenic_name, :scenic_code, :province, :city, :district, :address, :longitude, :latitude,
                    :description, :opening_hours, :contact_phone, :cover_image_url, :map_base_image_url,
                    :map_center_lng, :map_center_lat, :default_zoom, :min_zoom, :max_zoom, :map_bounds_json,
                    :status, :deleted, :create_by, :create_time, :update_by, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_scenic_area(self, scenic_area_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update scenic_area
                set {", ".join(assignments)}
                where id = :id and deleted = 0
                """
            ),
            {**updates, "id": scenic_area_id},
        )
        self.session.commit()

    def logical_delete_scenic_area(self, scenic_area_id: int) -> None:
        self.session.execute(
            text(
                """
                update scenic_area
                set deleted = 1, status = 0, update_time = now()
                where id = :scenic_area_id and deleted = 0
                """
            ),
            {"scenic_area_id": scenic_area_id},
        )
        self.session.commit()

    def get_scenic_area_by_id(self, scenic_area_id: int, *, active_only: bool = False) -> dict[str, Any] | None:
        filters = ["id = :scenic_area_id", "deleted = 0"]
        if active_only:
            filters.append("status = 1")
        row = self.session.execute(
            text(
                f"""
                select *
                from scenic_area
                where {" and ".join(filters)}
                limit 1
                """
            ),
            {"scenic_area_id": scenic_area_id},
        ).mappings().first()
        return dict(row) if row else None

    def page_spots(
        self,
        *,
        offset: int,
        limit: int,
        scenic_area_id: int | None,
        spot_name: str | None,
        status: int | None,
    ) -> tuple[int, list[dict[str, Any]]]:
        filters = ["deleted = 0"]
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if spot_name:
            filters.append("spot_name like :spot_name")
            params["spot_name"] = f"%{spot_name}%"
        if status is not None:
            filters.append("status = :status")
            params["status"] = status
        where_clause = " and ".join(filters)
        total = self.session.execute(
            text(f"select count(*) from scenic_spot where {where_clause}"),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select *
                from scenic_spot
                where {where_clause}
                order by recommended_level desc, sort_no asc, id asc
                limit :limit offset :offset
                """
            ),
            params,
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def insert_spot(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into scenic_spot (
                    scenic_area_id, spot_name, poi_type, icon_type, spot_code, short_intro, description,
                    longitude, latitude, stay_duration_minutes, opening_hours, cover_image_url, audio_url,
                    video_url, knowledge_doc_id, recommended_level, sort_no, status, reservation_enabled,
                    reservation_notice, advance_reservation_days, min_advance_minutes, deleted, create_by,
                    create_time, update_by, update_time
                ) values (
                    :scenic_area_id, :spot_name, :poi_type, :icon_type, :spot_code, :short_intro, :description,
                    :longitude, :latitude, :stay_duration_minutes, :opening_hours, :cover_image_url, :audio_url,
                    :video_url, :knowledge_doc_id, :recommended_level, :sort_no, :status, :reservation_enabled,
                    :reservation_notice, :advance_reservation_days, :min_advance_minutes, :deleted, :create_by,
                    :create_time, :update_by, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_spot(self, spot_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update scenic_spot
                set {", ".join(assignments)}
                where id = :id and deleted = 0
                """
            ),
            {**updates, "id": spot_id},
        )
        self.session.commit()

    def logical_delete_spot(self, spot_id: int) -> None:
        self.session.execute(
            text(
                """
                update scenic_spot
                set deleted = 1, status = 0, update_time = now()
                where id = :spot_id and deleted = 0
                """
            ),
            {"spot_id": spot_id},
        )
        self.session.commit()

    def logical_delete_spots_by_scenic_area(self, scenic_area_id: int) -> None:
        self.session.execute(
            text(
                """
                update scenic_spot
                set deleted = 1, status = 0, update_time = now()
                where scenic_area_id = :scenic_area_id and deleted = 0
                """
            ),
            {"scenic_area_id": scenic_area_id},
        )
        self.session.commit()

    def get_spot_by_id(self, spot_id: int, *, active_only: bool = False) -> dict[str, Any] | None:
        filters = ["id = :spot_id", "deleted = 0"]
        if active_only:
            filters.append("status = 1")
        row = self.session.execute(
            text(
                f"""
                select *
                from scenic_spot
                where {" and ".join(filters)}
                limit 1
                """
            ),
            {"spot_id": spot_id},
        ).mappings().first()
        return dict(row) if row else None

    def list_active_spots_by_scenic_area_id(self, scenic_area_id: int) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select *
                from scenic_spot
                where scenic_area_id = :scenic_area_id
                  and status = 1
                  and deleted = 0
                order by recommended_level desc, sort_no asc, id asc
                """
            ),
            {"scenic_area_id": scenic_area_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_active_geo_features_by_scenic_area_id(self, scenic_area_id: int) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select *
                from scenic_geo_feature
                where scenic_area_id = :scenic_area_id
                  and status = 1
                  and deleted = 0
                order by create_time desc, id desc
                """
            ),
            {"scenic_area_id": scenic_area_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def get_geo_feature_by_id(self, feature_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select *
                from scenic_geo_feature
                where id = :feature_id
                  and deleted = 0
                limit 1
                """
            ),
            {"feature_id": feature_id},
        ).mappings().first()
        return dict(row) if row else None

    def insert_geo_feature(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into scenic_geo_feature (
                    scenic_area_id, feature_name, feature_type, geometry_type, feature_sub_type, length_meters,
                    properties_json, geojson, status, deleted, create_time, update_time
                ) values (
                    :scenic_area_id, :feature_name, :feature_type, :geometry_type, :feature_sub_type, :length_meters,
                    :properties_json, :geojson, :status, :deleted, :create_time, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_geo_feature(self, feature_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update scenic_geo_feature
                set {", ".join(assignments)}
                where id = :id and deleted = 0
                """
            ),
            {**updates, "id": feature_id},
        )
        self.session.commit()

    def logical_delete_geo_feature(self, feature_id: int) -> None:
        self.session.execute(
            text(
                """
                update scenic_geo_feature
                set deleted = 1, status = 0, update_time = now()
                where id = :feature_id and deleted = 0
                """
            ),
            {"feature_id": feature_id},
        )
        self.session.commit()

    def logical_delete_geo_features_by_scenic_area(self, scenic_area_id: int) -> None:
        self.session.execute(
            text(
                """
                update scenic_geo_feature
                set deleted = 1, status = 0, update_time = now()
                where scenic_area_id = :scenic_area_id and deleted = 0
                """
            ),
            {"scenic_area_id": scenic_area_id},
        )
        self.session.commit()

    def list_map_routes_by_scenic_area_id(self, scenic_area_id: int) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select tr.id,
                       tr.scenic_area_id,
                       tr.route_name,
                       tr.route_type,
                       tr.suitable_crowd,
                       tr.duration_minutes,
                       tr.distance_meters,
                       tr.description,
                       tr.recommended_reason,
                       trg.geojson,
                       trg.version as geo_version
                from tour_route tr
                left join (
                    select a.route_id, a.scenic_area_id, a.geojson, a.version
                    from tour_route_geo a
                    inner join (
                        select route_id, scenic_area_id, max(version) as max_version
                        from tour_route_geo
                        where status = 1
                        group by route_id, scenic_area_id
                    ) b on a.route_id = b.route_id
                       and a.scenic_area_id = b.scenic_area_id
                       and a.version = b.max_version
                    where a.status = 1
                ) trg on tr.id = trg.route_id and tr.scenic_area_id = trg.scenic_area_id
                where tr.scenic_area_id = :scenic_area_id
                  and tr.status = 1
                  and tr.deleted = 0
                order by tr.create_time desc, tr.id desc
                """
            ),
            {"scenic_area_id": scenic_area_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def logical_delete_routes_by_scenic_area(self, scenic_area_id: int) -> None:
        self.session.execute(
            text(
                """
                update tour_route
                set deleted = 1, status = 0, update_time = now()
                where scenic_area_id = :scenic_area_id
                  and deleted = 0
                """
            ),
            {"scenic_area_id": scenic_area_id},
        )
        self.session.commit()

    def page_routes(
        self,
        *,
        offset: int,
        limit: int,
        scenic_area_id: int | None,
        route_name: str | None,
        status: int | None,
    ) -> tuple[int, list[dict[str, Any]]]:
        filters = ["deleted = 0"]
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if scenic_area_id is not None:
            filters.append("scenic_area_id = :scenic_area_id")
            params["scenic_area_id"] = scenic_area_id
        if route_name:
            filters.append("route_name like :route_name")
            params["route_name"] = f"%{route_name}%"
        if status is not None:
            filters.append("status = :status")
            params["status"] = status
        where_clause = " and ".join(filters)
        total = self.session.execute(
            text(f"select count(*) from tour_route where {where_clause}"),
            params,
        ).scalar_one()
        rows = self.session.execute(
            text(
                f"""
                select *
                from tour_route
                where {where_clause}
                order by create_time desc, id desc
                limit :limit offset :offset
                """
            ),
            params,
        ).mappings().all()
        return int(total), [dict(row) for row in rows]

    def get_route_by_id(self, route_id: int, *, active_only: bool = False) -> dict[str, Any] | None:
        filters = ["id = :route_id", "deleted = 0"]
        if active_only:
            filters.append("status = 1")
        row = self.session.execute(
            text(
                f"""
                select *
                from tour_route
                where {" and ".join(filters)}
                limit 1
                """
            ),
            {"route_id": route_id},
        ).mappings().first()
        return dict(row) if row else None

    def insert_route(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into tour_route (
                    scenic_area_id, route_name, route_type, suitable_crowd, duration_minutes,
                    distance_meters, description, recommended_reason, status, deleted,
                    create_by, create_time, update_by, update_time
                ) values (
                    :scenic_area_id, :route_name, :route_type, :suitable_crowd, :duration_minutes,
                    :distance_meters, :description, :recommended_reason, :status, :deleted,
                    :create_by, :create_time, :update_by, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_route(self, route_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update tour_route
                set {", ".join(assignments)}
                where id = :id and deleted = 0
                """
            ),
            {**updates, "id": route_id},
        )
        self.session.commit()

    def list_route_spot_details(self, route_id: int) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select trs.id as relation_id,
                       trs.route_id,
                       trs.spot_id,
                       trs.sort_no,
                       trs.stay_duration_minutes,
                       trs.is_must_visit,
                       trs.remark,
                       ss.spot_name,
                       ss.poi_type,
                       ss.icon_type,
                       ss.spot_code,
                       ss.short_intro,
                       ss.description,
                       ss.cover_image_url,
                       ss.audio_url,
                       ss.video_url,
                       ss.knowledge_doc_id,
                       ss.recommended_level,
                       ss.longitude,
                       ss.latitude
                from tour_route_spot trs
                left join scenic_spot ss on trs.spot_id = ss.id
                where trs.route_id = :route_id
                  and ss.deleted = 0
                  and ss.status = 1
                order by trs.sort_no is null asc, trs.sort_no asc, trs.id asc
                """
            ),
            {"route_id": route_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def batch_insert_route_spots(self, payloads: list[dict[str, Any]]) -> None:
        if not payloads:
            return
        self.session.execute(
            text(
                """
                insert into tour_route_spot (
                    route_id, spot_id, sort_no, stay_duration_minutes, is_must_visit, remark, create_time
                ) values (
                    :route_id, :spot_id, :sort_no, :stay_duration_minutes, :is_must_visit, :remark, :create_time
                )
                """
            ),
            payloads,
        )
        self.session.commit()

    def get_latest_active_route_geo_by_route_id(self, route_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select id, route_id, scenic_area_id, geojson, version, status, create_time, update_time
                from tour_route_geo
                where route_id = :route_id
                  and status = 1
                order by version desc, id desc
                limit 1
                """
            ),
            {"route_id": route_id},
        ).mappings().first()
        return dict(row) if row else None

    def get_route_geo_by_id(self, route_geo_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select id, route_id, scenic_area_id, geojson, version, status, create_time, update_time
                from tour_route_geo
                where id = :route_geo_id
                limit 1
                """
            ),
            {"route_geo_id": route_geo_id},
        ).mappings().first()
        return dict(row) if row else None

    def insert_route_geo(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into tour_route_geo (
                    route_id, scenic_area_id, geojson, version, status, create_time, update_time
                ) values (
                    :route_id, :scenic_area_id, :geojson, :version, :status, :create_time, :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def update_route_geo(self, route_geo_id: int, updates: dict[str, Any]) -> None:
        assignments = [f"{column} = :{column}" for column in updates]
        assignments.append("update_time = now()")
        self.session.execute(
            text(
                f"""
                update tour_route_geo
                set {", ".join(assignments)}
                where id = :id
                """
            ),
            {**updates, "id": route_geo_id},
        )
        self.session.commit()

    def disable_route_geos_by_scenic_area(self, scenic_area_id: int) -> None:
        self.session.execute(
            text(
                """
                update tour_route_geo
                set status = 0, update_time = now()
                where scenic_area_id = :scenic_area_id
                  and status != 0
                """
            ),
            {"scenic_area_id": scenic_area_id},
        )
        self.session.commit()

    def list_route_ids_by_spot_id(self, spot_id: int) -> list[int]:
        rows = self.session.execute(
            text(
                """
                select distinct trs.route_id
                from tour_route_spot trs
                inner join tour_route tr on trs.route_id = tr.id
                where trs.spot_id = :spot_id
                  and tr.deleted = 0
                """
            ),
            {"spot_id": spot_id},
        ).all()
        return [int(row[0]) for row in rows]

    def delete_route_spot_relations(self, route_id: int) -> None:
        self.session.execute(
            text("delete from tour_route_spot where route_id = :route_id"),
            {"route_id": route_id},
        )
        self.session.commit()

    def logical_delete_route(self, route_id: int) -> None:
        self.session.execute(
            text(
                """
                update tour_route
                set deleted = 1, status = 0, update_time = now()
                where id = :route_id and deleted = 0
                """
            ),
            {"route_id": route_id},
        )
        self.session.commit()

    def disable_route_geos_by_route_id(self, route_id: int) -> None:
        self.session.execute(
            text(
                """
                update tour_route_geo
                set status = 0, update_time = now()
                where route_id = :route_id
                  and status != 0
                """
            ),
            {"route_id": route_id},
        )
        self.session.commit()

    def list_geo_features(self, scenic_area_id: int) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select *
                from scenic_geo_feature
                where scenic_area_id = :scenic_area_id
                  and deleted = 0
                order by create_time desc, id desc
                """
            ),
            {"scenic_area_id": scenic_area_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def list_route_geos(self, route_id: int) -> list[dict[str, Any]]:
        rows = self.session.execute(
            text(
                """
                select id, route_id, scenic_area_id, geojson, version, status, create_time, update_time
                from tour_route_geo
                where route_id = :route_id
                order by version desc, id desc
                """
            ),
            {"route_id": route_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def get_latest_agent_route_geo(self, user_id: int, scenic_area_id: int) -> dict[str, Any] | None:
        row = self.session.execute(
            text(
                """
                select id, user_id, scenic_area_id, route_name, agent_session_code, tenant_id, app_code,
                       assistant_code, channel, end_user_id, request_context_json, geojson, spot_ids_json,
                       spot_names_json, distance_meters, spot_count, road_segment_count, create_time, update_time
                from agent_route_geo
                where user_id = :user_id
                  and scenic_area_id = :scenic_area_id
                order by create_time desc, id desc
                limit 1
                """
            ),
            {"user_id": user_id, "scenic_area_id": scenic_area_id},
        ).mappings().first()
        return dict(row) if row else None

    def insert_agent_route_geo(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into agent_route_geo (
                    user_id,
                    scenic_area_id,
                    route_name,
                    agent_session_code,
                    tenant_id,
                    app_code,
                    assistant_code,
                    channel,
                    end_user_id,
                    request_context_json,
                    geojson,
                    spot_ids_json,
                    spot_names_json,
                    distance_meters,
                    spot_count,
                    road_segment_count,
                    create_time,
                    update_time
                ) values (
                    :user_id,
                    :scenic_area_id,
                    :route_name,
                    :agent_session_code,
                    :tenant_id,
                    :app_code,
                    :assistant_code,
                    :channel,
                    :end_user_id,
                    :request_context_json,
                    :geojson,
                    :spot_ids_json,
                    :spot_names_json,
                    :distance_meters,
                    :spot_count,
                    :road_segment_count,
                    :create_time,
                    :update_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)

    def insert_interaction_log(self, payload: dict[str, Any]) -> int:
        result = self.session.execute(
            text(
                """
                insert into map_interaction_log (
                    user_id,
                    session_id,
                    scenic_area_id,
                    spot_id,
                    route_id,
                    action_type,
                    action_source,
                    agent_result_json,
                    remark,
                    create_time
                ) values (
                    :user_id,
                    :session_id,
                    :scenic_area_id,
                    :spot_id,
                    :route_id,
                    :action_type,
                    :action_source,
                    :agent_result_json,
                    :remark,
                    :create_time
                )
                """
            ),
            payload,
        )
        self.session.commit()
        return int(result.lastrowid)
