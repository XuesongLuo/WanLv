from langchain.agents import create_agent

from agent_service.core.memory import ChatHistoryManager
from agent_service.core.tools import get_default_middleware, get_default_tools
from model.factory import chat_mod
from utils.runtime_context import reset_runtime_context, set_runtime_context


class ReactAgent:
    def __init__(self):
        self.agent = create_agent(
            model=chat_mod,
            tools=get_default_tools(),
            middleware=get_default_middleware(),
        )
        self.history_manager = ChatHistoryManager()

    def execute_stream(self, query: str, session_id: str = "default"):
        # 获取格式化后的历史消息
        messages = self.history_manager.get_formatted_messages(session_id)

        # 添加新的用户消息
        input_dict = {
            "messages": messages + [
                {"role": "user", "content": query},
            ]
        }

        full_response = ""
        initial_message_count = len(input_dict["messages"])

        prompt_context = {
            "query": query,
            "context_note": "",
        }

        for chunk in self.agent.stream(input_dict, stream_mode="values", context=prompt_context):
            if len(chunk["messages"]) > initial_message_count:
                latest_message = chunk["messages"][-1]
                if hasattr(latest_message, "content"):
                    chunk_content = latest_message.content.strip() + "\n"
                    if not chunk_content.strip().startswith("用户:"):
                        full_response += chunk_content
                        yield chunk_content

        self.history_manager.save_message_history(session_id, query, full_response.strip())

    def execute_invoke(
        self,
        query: str,
        session_id: str = "default",
        context_note: str | None = None,
        *,
        user_id: int | None = None,
        tenant_id: str | None = None,
        app_code: str | None = None,
        assistant_code: str | None = None,
        channel: str | None = None,
        end_user_id: str | None = None,
        report_date: str | None = None,
        scenic_area_id: int | None = None,
        scenic_area_name: str | None = None,
        session_type: str = "CONSULTATION",
        user_name: str | None = None,
        user_nickname: str | None = None,
        age: int | None = None,
        gender: str | None = None,
        message_type: str = "text",
        context_json: dict | None = None,
        metadata_json: dict | None = None,
        runtime_context_payload: dict | None = None,
    ):
        # 获取格式化后的历史消息
        messages = self.history_manager.get_formatted_messages(session_id)

        # 为当前轮次补充附加上下文，但保存历史时仍保留原始用户问题
        user_content = query
        if context_note:
            user_content = f"{context_note}\n\n用户问题：{query}"

        input_dict = {
            "messages": messages + [
                {"role": "user", "content": user_content},
            ]
        }

        prompt_context = {
            "query": query,
            "context_note": context_note or "",
        }
        if runtime_context_payload:
            prompt_context.update(runtime_context_payload)
        elif scenic_area_id is not None or scenic_area_name:
            # Backward compatibility for old callers. New adapters should pass runtime_context_payload.
            prompt_context.update(
                {
                    "scenic_area_id": scenic_area_id,
                    "scenic_area_name": scenic_area_name,
                    "retrieval_prefix": scenic_area_name,
                }
            )

        token = set_runtime_context(prompt_context)
        try:
            response = self.agent.invoke(input_dict, context=prompt_context)
            ai_message = response["messages"][-1]
            answer = ai_message.content.strip()
        finally:
            reset_runtime_context(token)

        self.history_manager.save_message_history(
            session_id,
            query,
            answer,
            user_id=user_id,
            tenant_id=tenant_id,
            app_code=app_code,
            assistant_code=assistant_code,
            channel=channel,
            end_user_id=end_user_id,
            report_date=report_date,
            scenic_area_id=scenic_area_id,
            session_type=session_type,
            user_name=user_name,
            user_nickname=user_nickname,
            age=age,
            gender=gender,
            message_type=message_type,
            context_json=context_json,
            metadata_json=metadata_json,
        )
        return answer

    def clear_history(self, session_id: str = "default"):
        """清空指定会话的历史记录。"""
        self.history_manager.clear_message_history(session_id)


if __name__ == "__main__":
    agent = ReactAgent()
    res = agent.execute_invoke("我想明天带老人去灵山胜境玩，一日游怎么安排？")
    print(res)
