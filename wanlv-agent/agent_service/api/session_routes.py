from fastapi import APIRouter

from agent_service.api.runtime import empty_analysis, ensure_feature_enabled
from pojo.dto.agent_session_analysis_request_dto import AgentSessionAnalysisRequestDTO
from pojo.dto.session_analysis_trigger_dto import SessionAnalysisTriggerDTO
from pojo.dto.session_binding_dto import SessionBindingDTO
from pojo.vo.agent_session_analysis_response_vo import AgentSessionAnalysisResponseVO
from pojo.vo.session_analysis_result_vo import SessionAnalysisResultVO
from pojo.vo.session_binding_vo import SessionBindingVO
from utils.logger_handler import logger

router = APIRouter()


@router.post("/session-analysis/trigger", response_model=SessionAnalysisResultVO)
async def trigger_stored_session_analysis(request: SessionAnalysisTriggerDTO):
    ensure_feature_enabled("session-analysis")
    from service.agent_session_service import trigger_session_analysis

    return trigger_session_analysis(request)


@router.post("/session-analysis/query", response_model=SessionAnalysisResultVO)
async def query_stored_session_analysis(request: SessionAnalysisTriggerDTO):
    ensure_feature_enabled("session-analysis")
    from service.agent_session_service import query_session_analysis

    return query_session_analysis(request)


@router.post("/session/bind", response_model=SessionBindingVO)
async def bind_stored_session(request: SessionBindingDTO):
    ensure_feature_enabled("session-bind")
    from service.agent_session_service import bind_session

    return bind_session(request)


@router.post("/analyze-session", response_model=AgentSessionAnalysisResponseVO)
async def analyze_session(request: AgentSessionAnalysisRequestDTO):
    ensure_feature_enabled("session-analysis")
    try:
        from service.session_analysis_service import build_session_analysis

        analysis = build_session_analysis(request)
        return AgentSessionAnalysisResponseVO(message="会话分析完成", analysis=analysis)
    except Exception as exc:
        logger.exception("会话分析失败，session_id=%s", request.session_id)
        return AgentSessionAnalysisResponseVO(
            code=500,
            message=f"会话分析失败: {exc}",
            analysis=empty_analysis(),
        )
