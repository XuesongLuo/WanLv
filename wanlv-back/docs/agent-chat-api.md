# wanlv-back Agent Chat API

本文档用于前后端联调，描述 `wanlv-back` 当前暴露的 Agent 聊天相关接口，以及 `wanlv-back -> wanlv-agent` 的上下文字段透传规则。

## 1. 基础信息

- 服务地址：`http://127.0.0.1:8080`
- 接口前缀：`/agent`
- 请求格式：`application/json`
- 响应格式：`application/json`

统一响应结构：

```json
{
  "code": 200,
  "msg": "success",
  "data": {}
}
```

判断成功请始终以 `code === 200` 为准。

## 2. 接口总览

当前主要接口：

1. `POST /agent/chat`
2. `POST /agent/session-analysis`
3. `POST /agent/session/scenic-area/bind`

## 3. 聊天接口

### 3.1 地址

`POST /agent/chat`

完整示例：

`http://127.0.0.1:8080/agent/chat`

### 3.2 能力说明

后端在收到聊天请求后会：

1. 根据 `userId + 当前日期` 生成当天会话编码
2. 组装用户资料、景区信息和上下文信息
3. 转发给 `wanlv-agent /chat`
4. 接收 Agent 响应并返回前端

### 3.3 请求参数

请求体对应 `ChatAskDTO`。

最小请求示例：

```json
{
  "userId": 10001,
  "content": "灵山胜境适合两天玩吗？"
}
```

完整请求示例：

```json
{
  "userId": 10001,
  "content": "灵山胜境适合两天玩吗？",
  "messageType": "text",
  "voiceText": null,
  "scenicAreaId": 4,
  "scenicAreaSource": "FRONTEND",
  "scenicAreaConfirmed": 1,
  "sourceType": "SCENIC_DETAIL",
  "sourceId": "4",
  "tenantId": "wanlv",
  "appCode": "wanlv-back",
  "assistantCode": "wanlv-travel-assistant",
  "channel": "web",
  "endUserId": "10001",
  "contextJson": {
    "pageCode": "scenic-detail"
  },
  "metadataJson": {
    "traceId": "trace-001"
  }
}
```

字段说明：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `userId` | `number` | 是 | 当前用户 ID |
| `content` | `string` | 否 | 文本提问内容 |
| `messageType` | `string` | 否 | 消息类型，默认 `text` |
| `voiceText` | `string \| null` | 否 | 语音转写文本 |
| `scenicAreaId` | `number \| null` | 否 | 已明确绑定的景区 ID |
| `scenicAreaSource` | `string \| null` | 否 | 景区来源，如 `FRONTEND`、`USER_CONFIRMED` |
| `scenicAreaConfirmed` | `number \| null` | 否 | 景区是否已确认，通常为 `0/1` |
| `sourceType` | `string \| null` | 否 | 提问入口，如 `GLOBAL_CHAT`、`SCENIC_DETAIL` |
| `sourceId` | `string \| null` | 否 | 来源业务对象 ID |
| `tenantId` | `string \| null` | 否 | 租户 ID，不传时由 backend 默认补 `wanlv` |
| `appCode` | `string \| null` | 否 | 应用编码，不传时默认补 `wanlv-back` |
| `assistantCode` | `string \| null` | 否 | assistant 编码，不传时默认补 `wanlv-travel-assistant` |
| `channel` | `string \| null` | 否 | 渠道，如 `web`、`app`，不传时默认补 `backend` |
| `endUserId` | `string \| null` | 否 | 终端用户标识，不传时默认用 `userId` 字符串 |
| `contextJson` | `object \| null` | 否 | 业务上下文扩展 |
| `metadataJson` | `object \| null` | 否 | 链路与技术元数据扩展 |

### 3.4 请求规则

必须满足：

1. `userId` 不能为空
2. `content` 和 `voiceText` 至少一个有值

推荐做法：

1. 文本消息传 `content`
2. 语音消息传 `messageType = "voice"` 并传 `voiceText`
3. 如果前端已经明确知道景区，尽量直接传 `scenicAreaId`
4. 如果有项目、渠道、trace 维度，尽量一起传入

### 3.5 后端向 Agent 透传规则

`wanlv-back` 当前会补齐并转发以下字段给 Agent：

- `tenant_id`
- `app_code`
- `assistant_code`
- `channel`
- `end_user_id`
- `context_json`
- `metadata_json`

其中：

- `context_json` 会自动补入 `sourceType`、`sourceId`、`scenicAreaSource`、`scenicAreaConfirmed`、`scenicAreaName`
- `metadata_json` 会自动补入 `clientMessageType`、`backendSource = "wanlv-back"`

### 3.6 成功响应

响应体 `data` 对应 `ChatAnswerVO`。

示例：

```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "answer": "可以，两天会更从容。",
    "sessionId": "session_20260619_10001",
    "sessionCode": "session_20260619_10001",
    "tenantId": "wanlv",
    "appCode": "wanlv-back",
    "assistantCode": "wanlv-travel-assistant",
    "channel": "web",
    "endUserId": "10001",
    "reportDate": "2026-06-19",
    "sessionType": "SCENIC_SERVICE",
    "scenicAreaId": 4,
    "scenicAreaConfirmed": 1,
    "detectedScenicAreaId": 4,
    "detectedScenicAreaName": "灵山胜境",
    "detectionConfidence": 0.92,
    "needScenicAreaConfirm": false
  }
}
```

字段说明：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `answer` | `string` | Agent 回复 |
| `sessionId` | `string` | 当前可用会话标识，当前阶段与 `sessionCode` 保持一致 |
| `sessionCode` | `string` | 业务会话编码，前后端和 Agent 共用 |
| `tenantId` | `string \| null` | 租户 ID |
| `appCode` | `string \| null` | 应用编码 |
| `assistantCode` | `string \| null` | assistant 编码 |
| `channel` | `string \| null` | 渠道 |
| `endUserId` | `string \| null` | 终端用户标识 |
| `reportDate` | `string` | 会话日期 |
| `sessionType` | `string` | `CONSULTATION` 或 `SCENIC_SERVICE` |
| `scenicAreaId` | `number \| null` | 当前绑定景区 ID |
| `scenicAreaConfirmed` | `number \| null` | 景区是否已确认 |
| `detectedScenicAreaId` | `number \| null` | Agent 识别出的候选景区 ID |
| `detectedScenicAreaName` | `string \| null` | Agent 识别出的候选景区名称 |
| `detectionConfidence` | `number \| null` | 候选景区置信度 |
| `needScenicAreaConfirm` | `boolean` | 是否建议继续引导用户确认景区 |

### 3.7 失败响应

```json
{
  "code": 500,
  "msg": "调用 Agent 聊天服务失败",
  "data": null
}
```

### 3.8 前端联调建议

建议前端每轮聊天后缓存：

1. `sessionId`
2. `sessionCode`
3. `tenantId`
4. `appCode`
5. `assistantCode`
6. `channel`
7. `endUserId`
8. `reportDate`
9. `scenicAreaId`
10. `scenicAreaConfirmed`
11. `sessionType`

## 4. 会话分析

### 4.1 地址

`POST /agent/session-analysis`

### 4.2 请求示例

```json
{
  "userId": 10001,
  "reportDate": "2026-06-19"
}
```

### 4.3 成功响应

```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "summary": "本次会话主要围绕灵山胜境两天游进行咨询。",
    "overallSentiment": "positive",
    "sentimentScore": 86.5,
    "focusTopics": ["两天路线", "演出安排"],
    "interestTags": ["休闲游", "周末出行"],
    "serviceSuggestions": ["补充演出时间表"],
    "knowledgeGapPoints": ["尚未确认同行人数"]
  }
}
```

## 5. 绑定会话景区

### 5.1 地址

`POST /agent/session/scenic-area/bind`

### 5.2 请求示例

```json
{
  "userId": 10001,
  "scenicAreaId": 4,
  "scenicAreaSource": "USER_CONFIRMED",
  "scenicAreaConfirmed": 1,
  "sessionType": "SCENIC_SERVICE"
}
```

### 5.3 成功响应

```json
{
  "code": 200,
  "msg": "success",
  "data": 12
}
```

当前 `data` 返回的是 Agent 侧会话主键 ID。

## 6. 推荐前端状态

```ts
interface ChatState {
  sessionId: string | null
  sessionCode: string | null
  tenantId: string | null
  appCode: string | null
  assistantCode: string | null
  channel: string | null
  endUserId: string | null
  reportDate: string | null
  scenicAreaId: number | null
  scenicAreaConfirmed: number | null
  sessionType: 'CONSULTATION' | 'SCENIC_SERVICE' | null
}
```

## 7. axios 示例

```ts
import request from '@/utils/request'

export const agentChatApi = (data: {
  userId: number
  content?: string
  messageType?: string
  voiceText?: string | null
  scenicAreaId?: number | null
  scenicAreaSource?: string | null
  scenicAreaConfirmed?: number | null
  sourceType?: string | null
  sourceId?: string | null
  tenantId?: string | null
  appCode?: string | null
  assistantCode?: string | null
  channel?: string | null
  endUserId?: string | null
  contextJson?: Record<string, unknown> | null
  metadataJson?: Record<string, unknown> | null
}) => request.post('/agent/chat', data)

export const analyzeSessionApi = (data: {
  userId: number
  reportDate?: string | null
}) => request.post('/agent/session-analysis', data)

export const bindSessionScenicAreaApi = (data: {
  userId: number
  scenicAreaId: number
  scenicAreaSource?: string
  scenicAreaConfirmed?: number
  sessionType?: string
}) => request.post('/agent/session/scenic-area/bind', data)
```

## 8. 联调注意事项

1. 当前 `sessionId` 与 `sessionCode` 一致，都是可用会话标识。
2. 后续如果 backend 引入本地会话主键，`sessionId` 语义可能再拆分，届时会更新文档。
3. 如果前端已经知道景区，建议直接传 `scenicAreaId`。
4. `tenantId/appCode/assistantCode/channel/endUserId` 建议尽早在前端接入，方便后续多项目隔离。
5. `contextJson` 和 `metadataJson` 适合承载页面来源、traceId、实验参数等扩展信息。
