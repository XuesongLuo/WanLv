package com.example.wanlvback.pojo.dto;

import lombok.Builder;
import lombok.Data;

import java.io.Serializable;

@Data
@Builder
public class AgentRequestContextDTO implements Serializable {

    private String serviceName;
    private String protocolVersion;
    private String adapterCode;
    private String sessionCode;
    private String tenantId;
    private String appCode;
    private String assistantCode;
    private String channel;
    private String endUserId;
    private Long userId;
    private Long scenicAreaId;
    private String toolOperation;
}
