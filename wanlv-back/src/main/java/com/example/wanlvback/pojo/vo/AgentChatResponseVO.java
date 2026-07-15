package com.example.wanlvback.pojo.vo;

import com.alibaba.fastjson.annotation.JSONField;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

import java.io.Serializable;

/**
 * Agent chat response payload.
 */
@Data
public class AgentChatResponseVO implements Serializable {

    private Integer code;
    private String message;

    @JSONField(name = "session_id")
    @JsonProperty("session_id")
    private String sessionId;

    @JSONField(name = "session_code")
    @JsonProperty("session_code")
    private String sessionCode;

    @JSONField(name = "tenant_id")
    @JsonProperty("tenant_id")
    private String tenantId;

    @JSONField(name = "app_code")
    @JsonProperty("app_code")
    private String appCode;

    @JSONField(name = "assistant_code")
    @JsonProperty("assistant_code")
    private String assistantCode;

    private String channel;

    @JSONField(name = "end_user_id")
    @JsonProperty("end_user_id")
    private String endUserId;

    private String response;

    @JSONField(name = "detected_scenic_area_id")
    @JsonProperty("detected_scenic_area_id")
    private Long detectedScenicAreaId;

    @JSONField(name = "detected_scenic_area_name")
    @JsonProperty("detected_scenic_area_name")
    private String detectedScenicAreaName;

    @JSONField(name = "detection_confidence")
    @JsonProperty("detection_confidence")
    private Double detectionConfidence;

    @JSONField(name = "need_scenic_area_confirm")
    @JsonProperty("need_scenic_area_confirm")
    private Boolean needScenicAreaConfirm;

    @JSONField(name = "session_type_suggestion")
    @JsonProperty("session_type_suggestion")
    private String sessionTypeSuggestion;
}
