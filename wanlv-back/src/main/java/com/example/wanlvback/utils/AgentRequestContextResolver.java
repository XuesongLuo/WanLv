package com.example.wanlvback.utils;

import com.example.wanlvback.pojo.dto.AgentRequestContextDTO;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.context.request.RequestAttributes;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import jakarta.servlet.http.HttpServletRequest;

@Component
public class AgentRequestContextResolver {

    public static final String HEADER_AGENT_SERVICE = "X-Agent-Service";
    public static final String HEADER_AGENT_PROTOCOL_VERSION = "X-Agent-Protocol-Version";
    public static final String HEADER_AGENT_ADAPTER = "X-Agent-Adapter";
    public static final String HEADER_AGENT_SESSION_CODE = "X-Agent-Session-Code";
    public static final String HEADER_AGENT_TENANT_ID = "X-Agent-Tenant-Id";
    public static final String HEADER_AGENT_APP_CODE = "X-Agent-App-Code";
    public static final String HEADER_AGENT_ASSISTANT_CODE = "X-Agent-Assistant-Code";
    public static final String HEADER_AGENT_CHANNEL = "X-Agent-Channel";
    public static final String HEADER_AGENT_END_USER_ID = "X-Agent-End-User-Id";
    public static final String HEADER_AGENT_USER_ID = "X-Agent-User-Id";
    public static final String HEADER_AGENT_SCENIC_AREA_ID = "X-Agent-Scenic-Area-Id";
    public static final String HEADER_AGENT_TOOL_OPERATION = "X-Agent-Tool-Operation";

    public AgentRequestContextDTO resolve(HttpServletRequest request) {
        if (request == null) {
            return AgentRequestContextDTO.builder().build();
        }
        return AgentRequestContextDTO.builder()
                .serviceName(getHeader(request, HEADER_AGENT_SERVICE))
                .protocolVersion(getHeader(request, HEADER_AGENT_PROTOCOL_VERSION))
                .adapterCode(getHeader(request, HEADER_AGENT_ADAPTER))
                .sessionCode(getHeader(request, HEADER_AGENT_SESSION_CODE))
                .tenantId(getHeader(request, HEADER_AGENT_TENANT_ID))
                .appCode(getHeader(request, HEADER_AGENT_APP_CODE))
                .assistantCode(getHeader(request, HEADER_AGENT_ASSISTANT_CODE))
                .channel(getHeader(request, HEADER_AGENT_CHANNEL))
                .endUserId(getHeader(request, HEADER_AGENT_END_USER_ID))
                .userId(parseLong(getHeader(request, HEADER_AGENT_USER_ID)))
                .scenicAreaId(parseLong(getHeader(request, HEADER_AGENT_SCENIC_AREA_ID)))
                .toolOperation(getHeader(request, HEADER_AGENT_TOOL_OPERATION))
                .build();
    }

    public AgentRequestContextDTO resolveCurrentRequest() {
        RequestAttributes attributes = RequestContextHolder.getRequestAttributes();
        if (!(attributes instanceof ServletRequestAttributes)) {
            return AgentRequestContextDTO.builder().build();
        }
        return resolve(((ServletRequestAttributes) attributes).getRequest());
    }

    public String summarize(AgentRequestContextDTO context) {
        if (context == null) {
            return "agentContext[empty]";
        }
        return String.format(
                "agentContext[service=%s, protocol=%s, adapter=%s, sessionCode=%s, tenantId=%s, appCode=%s, assistantCode=%s, channel=%s, endUserId=%s, userId=%s, scenicAreaId=%s, toolOperation=%s]",
                context.getServiceName(),
                context.getProtocolVersion(),
                context.getAdapterCode(),
                context.getSessionCode(),
                context.getTenantId(),
                context.getAppCode(),
                context.getAssistantCode(),
                context.getChannel(),
                context.getEndUserId(),
                context.getUserId(),
                context.getScenicAreaId(),
                context.getToolOperation()
        );
    }

    private String getHeader(HttpServletRequest request, String headerName) {
        String value = request.getHeader(headerName);
        return StringUtils.hasText(value) ? value.trim() : null;
    }

    private Long parseLong(String value) {
        if (!StringUtils.hasText(value)) {
            return null;
        }
        try {
            return Long.parseLong(value.trim());
        } catch (NumberFormatException ignored) {
            return null;
        }
    }
}
