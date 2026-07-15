# Agent UML Overview

这份文档把当前 `wanlv-agent` 的核心结构和聊天请求主链路整理成 Mermaid UML，方便在本地直接预览。

建议阅读顺序：

1. 先看“分层结构图”
2. 再看“核心类关系图”
3. 最后看“聊天请求时序图”

## 关键入口

- API 入口：[api_server.py](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/api_server.py)
- Agent 编排核心：[agent/react_agent.py](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/agent/react_agent.py)
- 聊天能力适配：[agent_service/adapters/wanlv/services/chat_capability_service.py](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/agent_service/adapters/wanlv/services/chat_capability_service.py)
- 会话记忆管理：[agent_service/core/memory/chat_history.py](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/agent_service/core/memory/chat_history.py)
- Agent 业务仓储：[agent_service/repositories/mysql/agent_chat_store.py](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/agent_service/repositories/mysql/agent_chat_store.py)

## 分层结构图

这张图比类图更适合先建立整体认知。

```mermaid
flowchart TD
    A["External Caller<br/>python-back / local debug"] --> B["FastAPI Entry<br/>api_server.py"]

    B --> C["Compatibility Service Layer<br/>service/agent_capability_service.py<br/>service/agent_session_service.py"]

    C --> D["Agent Orchestration<br/>agent/react_agent.py"]
    C --> E["Session Analysis<br/>service/session_analysis_service.py"]

    D --> F["Core Layer<br/>agent_service/core"]
    F --> F1["Tools Registry<br/>builtin tools + adapter tools"]
    F --> F2["Middleware<br/>dynamic prompt / logging / tool monitor"]
    F --> F3["Memory<br/>ChatHistoryManager"]
    F --> F4["Session Identity<br/>session code resolve"]
    F --> F5["Chat Context<br/>profile context"]

    F1 --> G["Wanlv Adapter Layer<br/>agent_service/adapters/wanlv"]
    G --> G1["Wanlv Services<br/>chat/session/binding/scenic-area"]
    G --> G2["Wanlv Tools<br/>reservation / route"]
    G --> G3["Wanlv Clients<br/>backend client + request context"]

    F3 --> H["Repositories<br/>agent_service/repositories"]
    H --> H1["MySQL Repository<br/>AgentChatStore"]
    H --> H2["Vector Repository<br/>VectorStoreService"]

    F1 --> I["RAG Service<br/>rag/rag_service.py"]
    I --> H2

    G2 --> J["python-back Agent Internal APIs<br/>reservation / route"]
    G3 --> J
```

## 核心类关系图

这张图强调谁依赖谁、谁调用谁。

```mermaid
classDiagram
direction LR

class FastAPI {
  +/chat
  +/analyze-session
  +/session-analysis/trigger
  +/session-analysis/query
  +/session/bind
}

class AgentCapabilityService {
  +generate_chat_response()
  +build_chat_context()
}

class SessionService {
  +trigger_session_analysis()
  +query_session_analysis()
  +bind_session()
}

class ReactAgent {
  +execute_invoke()
  +execute_stream()
  -agent
  -history_manager
}

class ToolRegistry {
  +get_default_tools()
  +get_default_middleware()
}

class BuiltinTools {
  +rag_summarize()
  +get_current_datetime()
}

class ToolMiddleware {
  +monitor_tool()
  +log_before_model()
  +dynamic_prompt_switch()
}

class ChatHistoryManager {
  +get_formatted_messages()
  +save_message_history()
  +clear_message_history()
  -_generate_summary()
}

class AgentChatStore {
  +ensure_session()
  +append_visible_message()
  +get_latest_context_snapshot()
  +save_context_snapshot()
  +save_profile_snapshot_and_merge()
  +get_user_profile()
}

class SQLChatMessageHistory
class SessionIdentity {
  +resolve_session_code()
}

class WanlvChatAdapter {
  +detect_scenic_area()
  +build_user_profile_context()
}

class ReservationTools
class RouteTools
class WanlvBackendClient
class BackendRequestContext

class SessionAnalysisService {
  +build_session_analysis()
}

class RagSummarizeService
class VectorStoreService
class PythonBack

FastAPI --> AgentCapabilityService : /chat
FastAPI --> SessionService : session APIs
FastAPI --> SessionAnalysisService : /analyze-session

AgentCapabilityService --> SessionIdentity
AgentCapabilityService --> WanlvChatAdapter
AgentCapabilityService --> ReactAgent
AgentCapabilityService --> BackendRequestContext

ReactAgent --> ToolRegistry
ReactAgent --> ChatHistoryManager

ToolRegistry --> BuiltinTools
ToolRegistry --> ToolMiddleware
ToolRegistry --> ReservationTools
ToolRegistry --> RouteTools

BuiltinTools --> RagSummarizeService
RagSummarizeService --> VectorStoreService

ReservationTools --> WanlvBackendClient
RouteTools --> WanlvBackendClient
WanlvBackendClient --> PythonBack

ChatHistoryManager --> SQLChatMessageHistory
ChatHistoryManager --> AgentChatStore
ChatHistoryManager --> SessionAnalysisService

SessionService --> AgentChatStore
SessionService --> SessionAnalysisService
```

## 聊天请求时序图

这张图描述当前主链路：`python-back -> wanlv-agent -> 模型/工具/存储 -> python-back`。

```mermaid
sequenceDiagram
    autonumber

    participant U as User
    participant B as python-back
    participant API as wanlv-agent FastAPI
    participant ACS as AgentCapabilityService
    participant SID as SessionIdentity
    participant SCA as ScenicAreaService
    participant RCA as ReactAgent
    participant MEM as ChatHistoryManager
    participant LLM as LangChain Agent / Model
    participant TOOL as Builtin/Wanlv Tools
    participant WBC as WanlvBackendClient
    participant STORE as AgentChatStore
    participant SQL as SQLChatMessageHistory

    U->>B: 发起聊天请求
    B->>API: POST /chat
    API->>ACS: generate_chat_response(request)

    ACS->>SID: resolve_session_code(...)
    SID-->>ACS: session_code

    alt voice_text 存在
        ACS->>ACS: 使用 voice_text 作为 actual_query
    else 普通文本
        ACS->>ACS: 使用 query 作为 actual_query
    end

    ACS->>SCA: detect_scenic_area(query, scenic_area_id)
    SCA-->>ACS: ScenicAreaDetection
    ACS->>ACS: build_chat_context(...)
    ACS->>RCA: execute_invoke(actual_query, session_code, context_note, ...)

    RCA->>MEM: get_formatted_messages(session_code)
    MEM->>STORE: get_latest_context_snapshot(session_code)
    STORE-->>MEM: summary/profile snapshot
    MEM->>SQL: load history messages
    SQL-->>MEM: recent messages
    MEM-->>RCA: formatted messages

    RCA->>LLM: invoke(messages, context)

    opt 模型需要调用工具
        LLM->>TOOL: call tool(...)

        alt 内建工具
            TOOL->>TOOL: rag_summarize() / get_current_datetime()
        else 万旅业务工具
            TOOL->>WBC: request_backend(...)
            WBC->>B: 调用 reservation/map agent internal API
            B-->>WBC: backend JSON
            WBC-->>TOOL: tool result
        end

        TOOL-->>LLM: tool result
        LLM->>LLM: 继续生成最终回答
    end

    LLM-->>RCA: final answer

    RCA->>MEM: save_message_history(session_code, query, answer, ...)
    MEM->>SQL: append user/assistant messages
    MEM->>STORE: ensure_session(...)
    MEM->>STORE: append_visible_message(user)
    MEM->>STORE: append_visible_message(assistant)

    opt 达到 summary_frequency
        MEM->>STORE: get_latest_context_snapshot(...)
        MEM->>STORE: list_visible_messages / session data
        MEM->>STORE: save_context_snapshot(...)
        MEM->>STORE: save_profile_snapshot_and_merge(...)
    end

    RCA-->>ACS: answer
    ACS-->>API: answer + scenic detection
    API-->>B: AgentChatResponseVO
    B-->>U: 返回聊天结果
```

## 现在这套结构的阅读建议

- 如果你想看“请求怎么走”，优先看上面的时序图
- 如果你想看“模块怎么分层”，优先看分层结构图
- 如果你想看“代码依赖关系”，再看类关系图

## 本地查看建议

- 如果你用 VS Code，可以直接打开本文件，然后使用 Markdown 预览
- 如果 Mermaid 没渲染，通常是 Markdown 预览插件或 Mermaid 支持没开
- 如果你愿意，下一步我可以继续把“预约工具调用时序图”和“会话分析时序图”也补成单独两张
