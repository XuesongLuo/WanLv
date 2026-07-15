package com.example.wanlvback.pojo.entity;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.io.Serial;
import java.io.Serializable;
import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class AgentRouteGeo implements Serializable {

    @Serial
    private static final long serialVersionUID = 1L;

    private Long id;
    private Long userId;
    private Long scenicAreaId;
    private String routeName;
    private String agentSessionCode;
    private String tenantId;
    private String appCode;
    private String assistantCode;
    private String channel;
    private String endUserId;
    private String requestContextJson;
    private String geojson;
    private String spotIdsJson;
    private String spotNamesJson;
    private Double distanceMeters;
    private Integer spotCount;
    private Integer roadSegmentCount;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
