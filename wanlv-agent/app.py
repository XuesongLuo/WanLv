import time
import os

import streamlit as st
from agent.react_agent import ReactAgent
from rag.vector_store import get_vector_store_service
from utils.path_tool import get_abs_path
from utils.config_handler import chroma_conf
from utils.db_initializer import init_agent_schema

init_agent_schema()
# 运行方式：streamlit run app.py
# 标题
st.title("智能客服")
st.divider()

# 侧边栏
with st.sidebar:
    st.header("知识库管理")
    
    # 文件上传
    uploaded_files = st.file_uploader(
        "上传知识库文档",
        accept_multiple_files=True,
        type=chroma_conf["allow_knowledge_file_type"]
    )
    
    if uploaded_files:
        # 保存文件到data目录
        data_dir = get_abs_path(chroma_conf["data_path"])
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        for file in uploaded_files:
            file_path = os.path.join(data_dir, file.name)
            with open(file_path, "wb") as f:
                f.write(file.getbuffer())
            st.success(f"文件 {file.name} 上传成功")
        
        # 向量化处理
        if st.button("处理文档"):
            with st.spinner("正在处理文档..."):
                vs = get_vector_store_service()
                vs.load_document()
                st.success("文档处理完成，已添加到知识库")

if "agent" not in st.session_state:
    st.session_state["agent"] = ReactAgent()

if "message" not in st.session_state:
    st.session_state["message"] = [{"role": "assistant", "content": "你好，有什么可以帮助你？"}]

for message in st.session_state["message"]:
    st.chat_message(message["role"]).write(message["content"])

# 用户输入提示词
prompt = st.chat_input()

if prompt:
    st.chat_message("user").write(prompt)
    st.session_state["message"].append({"role": "user", "content": prompt})

    response_messages = []
    with st.spinner("智能客服思考中..."):
        res_stream = st.session_state["agent"].execute_stream(prompt)

        def capture(generator, cache_list):

            for chunk in generator:
                cache_list.append(chunk)

                for char in chunk:
                    time.sleep(0.01)
                    yield char

        st.chat_message("assistant").write_stream(capture(res_stream, response_messages))
        st.session_state["message"].append({"role": "assistant", "content": response_messages[-1]})
        st.rerun()
