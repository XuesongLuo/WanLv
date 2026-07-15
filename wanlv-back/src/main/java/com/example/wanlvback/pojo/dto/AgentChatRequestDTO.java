package com.example.wanlvback.pojo.dto;

import com.alibaba.fastjson.annotation.JSONField;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDate;
import java.util.Map;

/**
 * Backend-to-agent chat request payload.
 */
@Data
public class AgentChatRequestDTO implements Serializable {

    private String query;

    @JSONField(name = "session_id")
    @JsonProperty("session_id")
    private String sessionId;

    @JSONField(name = "user_id")
    @JsonProperty("user_id")
    private Long userId;

    @JSONField(name = "report_date")
    @JsonProperty("report_date")
    private LocalDate reportDate;

    @JSONField(name = "scenic_area_id")
    @JsonProperty("scenic_area_id")
    private Long scenicAreaId;

    @JSONField(name = "scenic_area_name")
    @JsonProperty("scenic_area_name")
    private String scenicAreaName;

    @JSONField(name = "user_nickname")
    @JsonProperty("user_nickname")
    private String userNickname;

    @JSONField(name = "user_name")
    @JsonProperty("user_name")
    private String userName;

    private Integer age;

    private String gender;

    @JSONField(name = "message_type")
    @JsonProperty("message_type")
    private String messageType;

    @JSONField(name = "voice_text")
    @JsonProperty("voice_text")
    private String voiceText;

    @JSONField(name = "user_profile")
    @JsonProperty("user_profile")
    private Map<String, Object> userProfile;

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

    @JSONField(name = "context_json")
    @JsonProperty("context_json")
    private Map<String, Object> contextJson;

    @JSONField(name = "metadata_json")
    @JsonProperty("metadata_json")
    private Map<String, Object> metadataJson;
}
