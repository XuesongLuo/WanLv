package com.example.wanlvback.service.impl;

import com.example.wanlvback.constant.MessageConstant;
import com.example.wanlvback.exception.BaseException;
import com.example.wanlvback.mapper.ScenicAreaMapper;
import com.example.wanlvback.mapper.SysNormalUserMapper;
import com.example.wanlvback.pojo.dto.ChatAskDTO;
import com.example.wanlvback.pojo.dto.SessionAnalysisTriggerDTO;
import com.example.wanlvback.pojo.dto.SessionScenicAreaBindDTO;
import com.example.wanlvback.pojo.entity.ScenicArea;
import com.example.wanlvback.pojo.entity.SysNormalUser;
import com.example.wanlvback.pojo.vo.AgentChatResponseVO;
import com.example.wanlvback.pojo.vo.AgentSessionAnalysisVO;
import com.example.wanlvback.pojo.vo.ChatAnswerVO;
import com.example.wanlvback.pojo.vo.SessionAnalysisBatchVO;
import com.example.wanlvback.service.ChatService;
import com.example.wanlvback.utils.AgentChatHttpUtil;
import com.example.wanlvback.utils.AuthUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;


@Service
@Slf4j
public class ChatServiceImpl implements ChatService {

    private static final String SESSION_TYPE_CONSULTATION = "CONSULTATION";
    private static final String SESSION_TYPE_SCENIC_SERVICE = "SCENIC_SERVICE";
    private static final DateTimeFormatter SESSION_CODE_DATE_FORMATTER = DateTimeFormatter.ofPattern("yyyyMMdd");

    @Autowired
    private SysNormalUserMapper sysNormalUserMapper;

    @Autowired
    private ScenicAreaMapper scenicAreaMapper;

    @Autowired
    private AgentChatHttpUtil agentChatHttpUtil;

    @Value("${wanlv.agent.default-tenant-id:wanlv}")
    private String defaultTenantId;

    @Value("${wanlv.agent.default-app-code:wanlv-back}")
    private String defaultAppCode;

    @Value("${wanlv.agent.default-assistant-code:wanlv-travel-assistant}")
    private String defaultAssistantCode;

    @Value("${wanlv.agent.default-channel:backend}")
    private String defaultChannel;

    @Override
    public ChatAnswerVO ask(ChatAskDTO chatAskDTO) {
        validateChatAskDTO(chatAskDTO);

        LocalDate reportDate = LocalDate.now();
        SysNormalUser normalUser = getNormalUser(chatAskDTO.getUserId());
        String askContent = resolveAskContent(chatAskDTO);
        String sessionCode = buildSessionCode(chatAskDTO.getUserId(), reportDate);
        String scenicAreaName = resolveScenicAreaName(chatAskDTO.getScenicAreaId());

        AgentChatResponseVO agentResponse = agentChatHttpUtil.requestChat(
                sessionCode,
                chatAskDTO.getUserId(),
                reportDate,
                chatAskDTO.getScenicAreaId(),
                scenicAreaName,
                normalUser,
                chatAskDTO,
                askContent,
                resolveTenantId(chatAskDTO),
                resolveAppCode(chatAskDTO),
                resolveAssistantCode(chatAskDTO),
                resolveChannel(chatAskDTO),
                resolveEndUserId(chatAskDTO),
                buildContextJson(chatAskDTO, scenicAreaName),
                buildMetadataJson(chatAskDTO)
        );
        String resolvedSessionCode = resolveSessionCode(agentResponse, sessionCode);

        return ChatAnswerVO.builder()
                .answer(agentResponse.getResponse())
                .sessionId(resolvedSessionCode)
                .sessionCode(resolvedSessionCode)
                .tenantId(defaultIfBlank(agentResponse.getTenantId(), resolveTenantId(chatAskDTO)))
                .appCode(defaultIfBlank(agentResponse.getAppCode(), resolveAppCode(chatAskDTO)))
                .assistantCode(defaultIfBlank(agentResponse.getAssistantCode(), resolveAssistantCode(chatAskDTO)))
                .channel(defaultIfBlank(agentResponse.getChannel(), resolveChannel(chatAskDTO)))
                .endUserId(defaultIfBlank(agentResponse.getEndUserId(), resolveEndUserId(chatAskDTO)))
                .reportDate(reportDate)
                .sessionType(defaultIfBlank(agentResponse.getSessionTypeSuggestion(), resolveSessionType(chatAskDTO)))
                .scenicAreaId(chatAskDTO.getScenicAreaId())
                .scenicAreaConfirmed(chatAskDTO.getScenicAreaConfirmed())
                .detectedScenicAreaId(agentResponse.getDetectedScenicAreaId())
                .detectedScenicAreaName(agentResponse.getDetectedScenicAreaName())
                .detectionConfidence(agentResponse.getDetectionConfidence())
                .needScenicAreaConfirm(Boolean.TRUE.equals(agentResponse.getNeedScenicAreaConfirm()))
                .build();
    }

    @Override
    public AgentSessionAnalysisVO analyzeSession(SessionAnalysisTriggerDTO triggerDTO) {
        validateSuperAdminOperator(triggerDTO);
        if (triggerDTO.getUserId() == null) {
            throw new BaseException(MessageConstant.USER_ID_REQUIRED);
        }
        return agentChatHttpUtil.requestSessionAnalysisTrigger(triggerDTO);
    }

    @Override
    public SessionAnalysisBatchVO analyzeDailySessions(SessionAnalysisTriggerDTO triggerDTO) {
        validateSuperAdminOperator(triggerDTO);
        return buildDisabledBatchVO(resolveReportDate(triggerDTO == null ? null : triggerDTO.getReportDate()));
    }

    @Override
    public SessionAnalysisBatchVO analyzeDailySessions(LocalDate reportDate, boolean forceReanalyze) {
        return buildDisabledBatchVO(resolveReportDate(reportDate));
    }

    @Override
    public Long bindScenicArea(SessionScenicAreaBindDTO bindDTO) {
        if (bindDTO == null || bindDTO.getUserId() == null) {
            throw new BaseException(MessageConstant.USER_ID_REQUIRED);
        }
        if (bindDTO.getScenicAreaId() == null) {
            throw new BaseException(MessageConstant.SCENIC_AREA_ID_REQUIRED);
        }
        return agentChatHttpUtil.requestSessionScenicAreaBind(bindDTO);
    }

    private SessionAnalysisBatchVO buildDisabledBatchVO(LocalDate reportDate) {
        return SessionAnalysisBatchVO.builder()
                .reportDate(reportDate)
                .totalCount(0)
                .successCount(0)
                .skippedCount(0)
                .failedCount(0)
                .items(Collections.emptyList())
                .build();
    }

    private void validateSuperAdminOperator(SessionAnalysisTriggerDTO triggerDTO) {
        if (triggerDTO == null) {
            throw new BaseException(MessageConstant.REQUEST_EMPTY);
        }
        AuthUtil.requireSuperAdmin();
    }

    private void validateChatAskDTO(ChatAskDTO chatAskDTO) {
        if (chatAskDTO == null || chatAskDTO.getUserId() == null) {
            throw new BaseException(MessageConstant.USER_ID_REQUIRED);
        }
        if (!StringUtils.hasText(chatAskDTO.getContent()) && !StringUtils.hasText(chatAskDTO.getVoiceText())) {
            throw new BaseException(MessageConstant.ASK_CONTENT_REQUIRED);
        }
    }

    private SysNormalUser getNormalUser(Long userId) {
        SysNormalUser normalUser = sysNormalUserMapper.getById(userId);
        if (normalUser == null || (normalUser.getDeleted() != null && normalUser.getDeleted() == 1)) {
            throw new BaseException(MessageConstant.USER_NOT_FOUND);
        }
        return normalUser;
    }

    private String resolveAskContent(ChatAskDTO chatAskDTO) {
        if (StringUtils.hasText(chatAskDTO.getVoiceText())) {
            return chatAskDTO.getVoiceText().trim();
        }
        return chatAskDTO.getContent().trim();
    }

    private String resolveSessionType(ChatAskDTO chatAskDTO) {
        return chatAskDTO.getScenicAreaId() != null ? SESSION_TYPE_SCENIC_SERVICE : SESSION_TYPE_CONSULTATION;
    }

    private String resolveScenicAreaName(Long scenicAreaId) {
        if (scenicAreaId == null) {
            return null;
        }
        ScenicArea scenicArea = scenicAreaMapper.getActiveById(scenicAreaId);
        if (scenicArea == null) {
            scenicArea = scenicAreaMapper.getById(scenicAreaId);
        }
        return scenicArea == null ? null : scenicArea.getScenicName();
    }

    private String buildSessionCode(Long userId, LocalDate reportDate) {
        return "session_" + reportDate.format(SESSION_CODE_DATE_FORMATTER) + "_" + userId;
    }

    private String resolveTenantId(ChatAskDTO chatAskDTO) {
        return defaultIfBlank(chatAskDTO == null ? null : chatAskDTO.getTenantId(), defaultTenantId);
    }

    private String resolveAppCode(ChatAskDTO chatAskDTO) {
        return defaultIfBlank(chatAskDTO == null ? null : chatAskDTO.getAppCode(), defaultAppCode);
    }

    private String resolveAssistantCode(ChatAskDTO chatAskDTO) {
        return defaultIfBlank(chatAskDTO == null ? null : chatAskDTO.getAssistantCode(), defaultAssistantCode);
    }

    private String resolveChannel(ChatAskDTO chatAskDTO) {
        return defaultIfBlank(chatAskDTO == null ? null : chatAskDTO.getChannel(), defaultChannel);
    }

    private String resolveEndUserId(ChatAskDTO chatAskDTO) {
        String endUserId = chatAskDTO == null ? null : chatAskDTO.getEndUserId();
        if (StringUtils.hasText(endUserId)) {
            return endUserId.trim();
        }
        Long userId = chatAskDTO == null ? null : chatAskDTO.getUserId();
        return userId == null ? null : String.valueOf(userId);
    }

    private Map<String, Object> buildContextJson(ChatAskDTO chatAskDTO, String scenicAreaName) {
        Map<String, Object> contextJson = new LinkedHashMap<>();
        if (chatAskDTO != null && chatAskDTO.getContextJson() != null) {
            contextJson.putAll(chatAskDTO.getContextJson());
        }
        putIfAbsent(contextJson, "sourceType", normalizeBlank(chatAskDTO == null ? null : chatAskDTO.getSourceType()));
        putIfAbsent(contextJson, "sourceId", normalizeBlank(chatAskDTO == null ? null : chatAskDTO.getSourceId()));
        putIfAbsent(contextJson, "scenicAreaSource", normalizeBlank(chatAskDTO == null ? null : chatAskDTO.getScenicAreaSource()));
        putIfAbsent(contextJson, "scenicAreaConfirmed", chatAskDTO == null ? null : chatAskDTO.getScenicAreaConfirmed());
        putIfAbsent(contextJson, "scenicAreaName", scenicAreaName);
        return contextJson.isEmpty() ? null : contextJson;
    }

    private Map<String, Object> buildMetadataJson(ChatAskDTO chatAskDTO) {
        Map<String, Object> metadataJson = new LinkedHashMap<>();
        if (chatAskDTO != null && chatAskDTO.getMetadataJson() != null) {
            metadataJson.putAll(chatAskDTO.getMetadataJson());
        }
        putIfAbsent(metadataJson, "clientMessageType", defaultMessageType(chatAskDTO == null ? null : chatAskDTO.getMessageType()));
        putIfAbsent(metadataJson, "backendSource", "wanlv-back");
        return metadataJson.isEmpty() ? null : metadataJson;
    }

    private String resolveSessionCode(AgentChatResponseVO agentResponse, String fallbackSessionCode) {
        if (agentResponse == null) {
            return fallbackSessionCode;
        }
        String resolved = defaultIfBlank(agentResponse.getSessionId(), agentResponse.getSessionCode());
        return defaultIfBlank(resolved, fallbackSessionCode);
    }

    private LocalDate resolveReportDate(LocalDate reportDate) {
        return reportDate != null ? reportDate : LocalDate.now();
    }

    private String defaultMessageType(String messageType) {
        return StringUtils.hasText(messageType) ? messageType.trim() : "text";
    }

    private String normalizeBlank(String value) {
        return StringUtils.hasText(value) ? value.trim() : null;
    }

    private void putIfAbsent(Map<String, Object> target, String key, Object value) {
        if (!target.containsKey(key) && value != null) {
            target.put(key, value);
        }
    }

    private String defaultIfBlank(String value, String defaultValue) {
        return StringUtils.hasText(value) ? value : defaultValue;
    }
}
