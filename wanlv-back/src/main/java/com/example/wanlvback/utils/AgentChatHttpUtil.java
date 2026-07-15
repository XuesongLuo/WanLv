package com.example.wanlvback.utils;

import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONObject;
import com.example.wanlvback.exception.BaseException;
import com.example.wanlvback.pojo.dto.AgentChatRequestDTO;
import com.example.wanlvback.pojo.dto.ChatAskDTO;
import com.example.wanlvback.pojo.dto.SessionAnalysisTriggerDTO;
import com.example.wanlvback.pojo.dto.SessionScenicAreaBindDTO;
import com.example.wanlvback.pojo.entity.SysNormalUser;
import com.example.wanlvback.pojo.vo.AgentChatResponseVO;
import com.example.wanlvback.pojo.vo.AgentSessionAnalysisVO;
import com.example.wanlvback.pojo.vo.UserDigitalProfileVO;
import lombok.extern.slf4j.Slf4j;
import org.apache.http.client.config.RequestConfig;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.client.methods.HttpGet;
import org.apache.http.client.methods.HttpPost;
import org.apache.http.entity.StringEntity;
import org.apache.http.impl.client.CloseableHttpClient;
import org.apache.http.impl.client.HttpClients;
import org.apache.http.util.EntityUtils;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

import java.io.IOException;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Map;

@Component
@Slf4j
public class AgentChatHttpUtil {

    @Value("${wanlv.agent.base-url:http://127.0.0.1:8000}")
    private String agentBaseUrl;

    @Value("${wanlv.agent.connect-timeout-ms:5000}")
    private int agentConnectTimeoutMs;

    @Value("${wanlv.agent.read-timeout-ms:60000}")
    private int agentReadTimeoutMs;

    public AgentChatResponseVO requestChat(
            String sessionCode,
            Long userId,
            LocalDate reportDate,
            Long scenicAreaId,
            String scenicAreaName,
            SysNormalUser normalUser,
            ChatAskDTO chatAskDTO,
            String askContent,
            String tenantId,
            String appCode,
            String assistantCode,
            String channel,
            String endUserId,
            Map<String, Object> contextJson,
            Map<String, Object> metadataJson
    ) {
        AgentChatRequestDTO requestDTO = new AgentChatRequestDTO();
        requestDTO.setQuery(askContent);
        requestDTO.setSessionId(sessionCode);
        requestDTO.setUserId(userId);
        requestDTO.setReportDate(reportDate);
        requestDTO.setScenicAreaId(scenicAreaId);
        requestDTO.setScenicAreaName(scenicAreaName);
        requestDTO.setUserNickname(normalUser.getNickname());
        requestDTO.setAge(normalUser.getAge());
        requestDTO.setUserName(normalUser.getUsername());
        requestDTO.setGender(normalUser.getGender() == null ? null : String.valueOf(normalUser.getGender()));
        requestDTO.setMessageType(defaultMessageType(chatAskDTO.getMessageType()));
        requestDTO.setVoiceText(chatAskDTO.getVoiceText());
        requestDTO.setTenantId(tenantId);
        requestDTO.setAppCode(appCode);
        requestDTO.setAssistantCode(assistantCode);
        requestDTO.setChannel(channel);
        requestDTO.setEndUserId(endUserId);
        requestDTO.setContextJson(contextJson);
        requestDTO.setMetadataJson(metadataJson);

        String responseBody = postJson("/chat", JSON.toJSONString(requestDTO), sessionCode, "聊天");
        AgentChatResponseVO responseVO = JSON.parseObject(responseBody, AgentChatResponseVO.class);
        if (responseVO == null) {
            throw new BaseException("Agent 聊天响应解析失败");
        }
        if (responseVO.getCode() == null || responseVO.getCode() != 200 || !StringUtils.hasText(responseVO.getResponse())) {
            throw new BaseException(defaultIfBlank(responseVO.getMessage(), "Agent 聊天处理失败"));
        }
        return responseVO;
    }

    public AgentSessionAnalysisVO requestSessionAnalysisTrigger(SessionAnalysisTriggerDTO triggerDTO) {
        JSONObject requestJson = new JSONObject();
        requestJson.put("user_id", triggerDTO.getUserId());
        requestJson.put("report_date", triggerDTO.getReportDate() == null ? null : triggerDTO.getReportDate().toString());
        requestJson.put("force_reanalyze", Boolean.TRUE.equals(triggerDTO.getForceReanalyze()));

        String responseBody = postJson(
                "/session-analysis/trigger",
                requestJson.toJSONString(),
                String.valueOf(triggerDTO.getUserId()),
                "会话分析触发"
        );
        JSONObject responseJson = JSON.parseObject(responseBody);
        if (responseJson == null) {
            throw new BaseException("Agent 会话分析触发响应解析失败");
        }
        Integer code = responseJson.getInteger("code");
        if (code != null && code != 200) {
            throw new BaseException(defaultIfBlank(responseJson.getString("message"), "Agent 会话分析触发失败"));
        }
        JSONObject analysisJson = responseJson.getJSONObject("analysis");
        if (analysisJson == null) {
            throw new BaseException(defaultIfBlank(responseJson.getString("message"), "Agent 会话分析结果为空"));
        }
        return analysisJson.toJavaObject(AgentSessionAnalysisVO.class);
    }

    public Long requestSessionScenicAreaBind(SessionScenicAreaBindDTO bindDTO) {
        JSONObject requestJson = new JSONObject();
        requestJson.put("user_id", bindDTO.getUserId());
        requestJson.put("scenic_area_id", bindDTO.getScenicAreaId());
        requestJson.put("scenic_area_source", bindDTO.getScenicAreaSource());
        requestJson.put("scenic_area_confirmed", bindDTO.getScenicAreaConfirmed());
        requestJson.put("session_type", bindDTO.getSessionType());

        String responseBody = postJson(
                "/session/scenic-area/bind",
                requestJson.toJSONString(),
                String.valueOf(bindDTO.getUserId()),
                "景区绑定"
        );
        JSONObject responseJson = JSON.parseObject(responseBody);
        if (responseJson == null) {
            throw new BaseException("Agent 景区绑定响应解析失败");
        }
        Integer code = responseJson.getInteger("code");
        if (code != null && code != 200) {
            throw new BaseException(defaultIfBlank(responseJson.getString("message"), "Agent 景区绑定失败"));
        }
        return responseJson.getLong("agent_session_id");
    }

    public UserDigitalProfileVO requestUserProfile(Long userId) {
        if (userId == null) {
            throw new BaseException("userId不能为空");
        }

        String responseBody = getJson("/user-profile/" + userId, String.valueOf(userId), "用户画像查询");
        UserDigitalProfileVO profileVO = JSON.parseObject(responseBody, UserDigitalProfileVO.class);
        if (profileVO == null) {
            throw new BaseException("Agent 用户画像响应解析失败");
        }
        return profileVO;
    }

    private String postJson(String path, String jsonBody, String requestKey, String actionName) {
        String url = agentBaseUrl + path;
        try (CloseableHttpClient httpClient = HttpClients.createDefault()) {
            HttpPost httpPost = new HttpPost(url);
            httpPost.setConfig(buildRequestConfig());

            if (jsonBody != null) {
                StringEntity entity = new StringEntity(jsonBody, StandardCharsets.UTF_8);
                entity.setContentEncoding(StandardCharsets.UTF_8.name());
                entity.setContentType("application/json");
                httpPost.setEntity(entity);
            }

            try (CloseableHttpResponse response = httpClient.execute(httpPost)) {
                String responseBody = EntityUtils.toString(response.getEntity(), StandardCharsets.UTF_8);
                if (!StringUtils.hasText(responseBody)) {
                    throw new BaseException("Agent " + actionName + "服务返回为空");
                }
                return responseBody;
            }
        } catch (SocketTimeoutException e) {
            log.error(
                    "调用 Agent {} 接口超时，url={}, requestKey={}, connectTimeoutMs={}, readTimeoutMs={}",
                    actionName,
                    url,
                    requestKey,
                    agentConnectTimeoutMs,
                    agentReadTimeoutMs,
                    e
            );
            throw new BaseException("Agent " + actionName + "服务响应超时，请稍后重试");
        } catch (IOException e) {
            log.error("调用 Agent {} 接口失败，url={}, requestKey={}", actionName, url, requestKey, e);
            throw new BaseException("调用 Agent " + actionName + "服务失败");
        }
    }

    private String getJson(String path, String requestKey, String actionName) {
        String url = agentBaseUrl + path;
        try (CloseableHttpClient httpClient = HttpClients.createDefault()) {
            HttpGet httpGet = new HttpGet(url);
            httpGet.setConfig(buildRequestConfig());

            try (CloseableHttpResponse response = httpClient.execute(httpGet)) {
                String responseBody = EntityUtils.toString(response.getEntity(), StandardCharsets.UTF_8);
                if (!StringUtils.hasText(responseBody)) {
                    throw new BaseException("Agent " + actionName + "服务返回为空");
                }
                return responseBody;
            }
        } catch (SocketTimeoutException e) {
            log.error(
                    "调用 Agent {} 接口超时，url={}, requestKey={}, connectTimeoutMs={}, readTimeoutMs={}",
                    actionName,
                    url,
                    requestKey,
                    agentConnectTimeoutMs,
                    agentReadTimeoutMs,
                    e
            );
            throw new BaseException("Agent " + actionName + "服务响应超时，请稍后重试");
        } catch (IOException e) {
            log.error("调用 Agent {} 接口失败，url={}, requestKey={}", actionName, url, requestKey, e);
            throw new BaseException("调用 Agent " + actionName + "服务失败");
        }
    }

    private RequestConfig buildRequestConfig() {
        return RequestConfig.custom()
                .setConnectTimeout(agentConnectTimeoutMs)
                .setConnectionRequestTimeout(agentConnectTimeoutMs)
                .setSocketTimeout(agentReadTimeoutMs)
                .build();
    }

    private String defaultMessageType(String messageType) {
        return StringUtils.hasText(messageType) ? messageType : "text";
    }

    private String defaultIfBlank(String value, String defaultValue) {
        return StringUtils.hasText(value) ? value : defaultValue;
    }
}
