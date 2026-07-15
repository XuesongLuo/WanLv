# Agent Chat Storage Design

## Goal

This schema is designed for `wanlv-agent` to independently own:

1. Full-fidelity chat history shown back to end users
2. Compressed conversation context used as LLM memory
3. Long-term user digital profile derived from conversations

It intentionally does not depend on `wanlv-back` tables.

## Startup Initialization

The new agent chat schema is designed to auto-initialize during service startup.

Current behavior:

- `api_server.py` initializes the agent chat schema on FastAPI startup
- `app.py` initializes the same schema for Streamlit local debugging

Related files:

- [db/agent_chat_schema.sql](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/db/agent_chat_schema.sql)
- [utils/db_initializer.py](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/utils/db_initializer.py)
- [config/mysql.yml](/D:/CoWorkProjects/WanLvSystem/wanlv-agent/config/mysql.yml)

Important distinction:

- The old `SQLChatMessageHistory` flow can auto-create its own simple message table
- The new independent agent schema is now initialized explicitly by our startup initializer

Configuration:

- `mysql_agent_database`: target database for agent chat storage
- `mysql_auto_init_agent_schema`: whether to auto-create the database and tables

## Table Overview

### `agent_session`

Conversation thread metadata.

Use it for:
- session lifecycle
- session-to-user mapping
- latest context version lookup
- routing by source type or scenic area

### `agent_message`

Full chat transcript.

Use it for:
- rendering user-visible history
- replaying exact conversations
- audit and troubleshooting
- re-generating summaries when compression logic changes

Important fields:
- `role`: `user` / `assistant` / `system` / `tool`
- `content`: normalized text body
- `raw_payload`: original JSON payload when needed
- `is_visible_to_user`: hide internal tool/system messages from frontend if needed

### `agent_context_snapshot`

Versioned compressed memory for model continuation.

Use it for:
- reducing prompt size
- preserving conversation goals and facts
- carrying unresolved questions forward
- providing profile signals without replaying all old messages

Recommended read pattern for inference:
- latest active `agent_context_snapshot`
- latest 6-10 `agent_message`
- latest `agent_user_profile.profile_summary`

Recommended write pattern:
- create a new snapshot when message count or token count crosses a threshold
- mark old snapshot `is_active = 0`
- update `agent_session.latest_context_version`

### `agent_user_profile`

Long-term aggregated user profile.

Use it for:
- personalized prompt context
- downstream recommendation
- user segmentation
- sync-back to `python-back` later if needed

This table should store stable outputs after aggregation across many sessions, not raw session observations.

### `agent_user_profile_snapshot`

Per-session profile extraction snapshot.

Use it for:
- keeping an audit trail of why a profile changed
- backfilling aggregation logic later
- debugging profile drift

This table is optional but strongly recommended.

## Why Full History and Compressed Context Should Be Separate

They serve different purposes:

- `agent_message` is for exact replay and frontend history
- `agent_context_snapshot` is for prompt efficiency

If they are mixed into one structure:
- prompt assembly becomes harder
- re-compression is harder
- frontend history and model memory become tightly coupled

## Recommended Compression Payload

`summary_text` should not be a generic summary only.

`structured_memory_json` is recommended to include fields like:

```json
{
  "user_goal": "Plan a one-day trip in Lingshan",
  "confirmed_facts": {
    "travel_date": "tomorrow",
    "companions": ["elderly"],
    "scenic_area_id": 1
  },
  "preferences": ["light walking", "avoid crowds"],
  "open_questions": ["entry time", "reservation needed"],
  "completed_actions": ["route suggested"]
}
```

This works better than plain text for both:
- LLM continuation
- profile feature extraction

## Recommended Profile Strategy

Do not build digital profile from free-text summary only.

Use a two-layer approach:

1. Session extraction into `agent_user_profile_snapshot`
2. Cross-session aggregation into `agent_user_profile`

Recommended profile signals:
- `interest_tags`
- `focus_topics`
- `service_needs`
- `knowledge_gaps`
- `travel_style`
- `activity_level`
- `decision_style`
- `companions_preference`
- `preferred_scenic_areas`
- `sentiment_tendency`

## Suggested Runtime Flow

1. User message arrives
2. Insert into `agent_message`
3. Assemble prompt from:
   - latest active context snapshot
   - latest recent messages
   - aggregated user profile
4. Agent generates answer
5. Insert assistant message into `agent_message`
6. If compression threshold reached:
   - generate new `agent_context_snapshot`
   - optionally generate `agent_user_profile_snapshot`
   - update `agent_user_profile`

## Recommended Initial Scope

For first implementation, you can start with these four tables only:

- `agent_session`
- `agent_message`
- `agent_context_snapshot`
- `agent_user_profile`

Then add `agent_user_profile_snapshot` when you want profile auditability and reprocessing support.
