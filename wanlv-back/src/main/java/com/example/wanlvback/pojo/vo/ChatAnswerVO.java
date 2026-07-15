package com.example.wanlvback.pojo.vo;

import lombok.Builder;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDate;

/**
 * Frontend chat response payload.
 */
@Data
@Builder
public class ChatAnswerVO implements Serializable {

    private String answer;

    /**
     * Current usable session identifier for frontend continuity.
     * It currently mirrors agent session code until backend local session IDs are fully wired.
     */
    private String sessionId;

    private String sessionCode;
    private String tenantId;
    private String appCode;
    private String assistantCode;
    private String channel;
    private String endUserId;
    private LocalDate reportDate;

    private String sessionType;

    private Long scenicAreaId;

    private Integer scenicAreaConfirmed;

    private Long detectedScenicAreaId;

    private String detectedScenicAreaName;
    private Double detectionConfidence;

    private Boolean needScenicAreaConfirm;
}
