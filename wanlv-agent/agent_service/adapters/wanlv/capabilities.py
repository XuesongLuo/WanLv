from agent_service.adapters.wanlv.services.scenic_area_service import infer_scenic_name


def get_request_context_headers() -> list[str]:
    return ["X-Agent-Scenic-Area-Id"]


def infer_analysis_subject_name(text: str) -> str | None:
    return infer_scenic_name(text)
