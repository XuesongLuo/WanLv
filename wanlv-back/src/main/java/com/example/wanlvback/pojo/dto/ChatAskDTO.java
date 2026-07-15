package com.example.wanlvback.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.Map;

/**
 * Frontend chat request payload.
 */
@Data
public class ChatAskDTO implements Serializable {

    private Long userId;

    private String content;

    private String messageType;

    private String voiceText;
    private Long scenicAreaId;

    private String scenicAreaSource;

    private Integer scenicAreaConfirmed;

    private String sourceType;
    private String sourceId;

    private String tenantId;
    private String appCode;
    private String assistantCode;
    private String channel;
    private String endUserId;
    private Map<String, Object> contextJson;
    private Map<String, Object> metadataJson;
}
