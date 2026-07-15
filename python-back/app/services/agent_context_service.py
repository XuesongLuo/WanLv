from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.domain.report.schemas import AgentChatRequest
from app.repositories.map_repository import MapRepository


class AgentContextService:
    def __init__(self, db: Session) -> None:
        self.repository = MapRepository(db)

    def resolve_chat_context(self, payload: AgentChatRequest) -> dict[str, Any]:
        scenic = None
        confidence = None
        if payload.scenicAreaId is not None:
            scenic = self.repository.get_scenic_area_by_id(payload.scenicAreaId, active_only=True)
            confidence = 1.0 if scenic else None
        else:
            actual_query = (payload.voiceText or payload.query or "").strip()
            _, candidates = self.repository.page_scenic_areas(offset=0, limit=200, scenic_name=None, status=1)
            matches = [row for row in candidates if str(row.get("scenic_name") or "") in actual_query]
            if len(matches) == 1:
                scenic = matches[0]
                confidence = 1.0

        scenic_id = int(scenic["id"]) if scenic else payload.scenicAreaId
        scenic_name = str(scenic["scenic_name"]) if scenic else payload.scenicAreaName
        session_type = "SCENIC_SERVICE" if scenic_id is not None else "CONSULTATION"
        if scenic_id is not None:
            binding = f"当前已绑定景区：{scenic_name}（ID={scenic_id}）。" if scenic_name else f"当前已绑定景区ID：{scenic_id}。"
            note = "\n".join([
                binding,
                "本轮回答默认围绕当前已绑定景区展开，不要把问题理解成全局泛问，也不要主动切换到其他景区。",
                "如果用户问怎么玩、怎么安排、两小时怎么逛、路线怎么走等省略景区主语的问题，默认指当前已绑定景区。",
            ])
        else:
            note = "当前属于全景区咨询模式，请先给出通用建议；如需具体景区信息，可以提醒用户进一步确认。"
        return {
            "scenic_area_id": scenic_id,
            "scenic_area_name": scenic_name,
            "detection_confidence": confidence,
            "need_scenic_area_confirm": False,
            "session_type": session_type,
            "tourism_context_note": note,
            "retrieval_prefix": scenic_name,
        }
