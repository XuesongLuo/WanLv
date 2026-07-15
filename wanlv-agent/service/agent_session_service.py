from agent_service.adapters.registry import get_adapter_attr
from pojo.dto.session_analysis_trigger_dto import SessionAnalysisTriggerDTO
from pojo.dto.session_binding_dto import SessionBindingDTO
from pojo.vo.session_analysis_result_vo import SessionAnalysisResultVO
from pojo.vo.session_binding_vo import SessionBindingVO
from utils.config_handler import get_agent_service_metadata


def _supported_features() -> set[str]:
    return set(get_agent_service_metadata().get("supported_features") or [])


def _require_feature(feature: str) -> None:
    if feature not in _supported_features():
        raise RuntimeError(f"Agent feature is not enabled: {feature}")


def _load_adapter_session_handler(handler_name: str):
    adapter_code = get_agent_service_metadata().get("adapter_code")
    handler = get_adapter_attr(adapter_code, "services.session_service", handler_name)
    if not callable(handler):
        raise RuntimeError(f"Agent adapter does not implement session handler: {handler_name}")
    return handler


def trigger_session_analysis(trigger: SessionAnalysisTriggerDTO) -> SessionAnalysisResultVO:
    _require_feature("session-analysis")
    return _load_adapter_session_handler("trigger_session_analysis")(trigger)


def query_session_analysis(trigger: SessionAnalysisTriggerDTO) -> SessionAnalysisResultVO:
    _require_feature("session-analysis")
    return _load_adapter_session_handler("query_session_analysis")(trigger)


def bind_session(bind: SessionBindingDTO) -> SessionBindingVO:
    _require_feature("session-bind")
    return _load_adapter_session_handler("bind_session")(bind)


__all__ = [
    "bind_session",
    "query_session_analysis",
    "trigger_session_analysis",
]
