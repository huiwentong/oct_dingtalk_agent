# mcp_client.py
import asyncio
import traceback
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
from langchain.agents.middleware import wrap_model_call, ModelRequest, ModelResponse
from langchain_mcp_adapters.client import MultiServerMCPClient 
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.memory import InMemorySaver  
from langchain.agents.middleware import wrap_tool_call
from langchain.messages import ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain.tools import tool
from pprint import pprint
from langchain_core.tools import tool, BaseTool
from typing import List
from typing import Callable, Awaitable
import socket
import yaml
from pathlib import Path
import os
from importlib import reload
from utils import utils_tools
from rag import rag_retriver


# KEY = "sk-8cf59c243bfb4f7e87f6c413c4b3a988"
models = []
bad_models = []
for k,v in utils_tools.get_llm_info().items():
    print(f"正在初始化模型 {k}...")
    print(f"模型url {v[1]}...")
    llm = ChatOpenAI(
        model=k,
        api_key=v[0],
        base_url=v[1],
        timeout=60,
        max_retries=1,
    )
    models.append(llm)
    


@wrap_model_call
async def retry_model(
    request: ModelRequest,
    handler: Callable[[ModelRequest], Awaitable[ModelResponse]],
) -> ModelResponse:
    for index, model in enumerate(models):
        try:
            if model.model_name not in bad_models:
                print(f'Using model: {model.model_name}')
                return await handler(request.override(model=model))
        except Exception as e:
            bad_models.append(model.model_name)
            print(f"error occurs : {e}")


async def build_tools_from_config()-> List[BaseTool]:
    mcp_dict = utils_tools.get_mcps_dict()
    self_dir = Path(__file__).resolve().parent.as_posix()

    connection = {}

    for tool_name, tool_path in mcp_dict.items():
        connection[tool_name]= {
            "transport": "stdio",
            "command": f"{self_dir}/.venv/Scripts/python.exe",
            "args": [
                tool_path
            ]
        }
    
    client = MultiServerMCPClient(connections=connection)
    
    tools  = await client.get_tools()
    return tools



async def init_agent():
    global bad_models
    history_limit = SummarizationMiddleware(
        model=llm,
        trigger=("tokens", utils_tools.get_model_max_token()),
        keep=("messages", utils_tools.get_conversation_rounds()),
    )
    
    tools = []
    tools = await build_tools_from_config()

    
    
    rag_tool = rag_retriver.retrieve_context
    tools.append(rag_tool)

    prompt = utils_tools.get_sys_prompt()
    bad_models = []

    agent = create_agent(
        models[0], 
        tools, 
        system_prompt=prompt, 
        middleware=[
            history_limit,
            retry_model,
            ],
        checkpointer=InMemorySaver()
    )
    return agent


async def main(use_robot=False, revent:asyncio.Event=None):
    print("📡 正在尝试连接服务器...")
    try:
        
        await rag_retriver.init_vector()
        agent = await init_agent()
        print("\n" + "="*30 + "\n客户端就绪 (输入 exit 退出)\n" + "="*30)
        if use_robot:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            host = '127.0.0.1'
            server_socket.bind((host, utils_tools.get_socket_port()))
            server_socket.listen(5)
            print(f"[*] 服务端已启动，正在监听 {host}:{utils_tools.get_socket_port()}...")

            try:
                while True:
                    if revent:
                        if revent.is_set():
                            print('检查到重启事件，正在重启agent！')
                            agent = await init_agent()
                            print('重启agent完毕！')
                            revent.clear()
                    
                    client_conn, addr = server_socket.accept()
                    print(f"[+] 接受来自 {addr} 的连接")

                    while True:
                        data = client_conn.recv(utils_tools.get_max_socket_byte()).decode('utf-8')
                        if not data:
                            break
                        print(f"[-] 收到消息: {data}")

                        ding_data = eval(data)
                        uput = {"messages": [
                            {
                                "role": "user", 
                                "content": f"来自钉钉用户{ding_data['sender_name']}， 用户id{ding_data['sender_id']}的提问： {ding_data['message'].decode('utf-8')}"
                            }
                        ]}

                        config: RunnableConfig = {"configurable": {"thread_id": ding_data['sender_id']}}
                        final_text = "正在思考..."
                        async for chunk in agent.astream(uput, config=config, stream_mode="values"):
                            last_msg = chunk["messages"][-1]
                            if last_msg.type == "ai" and last_msg.content:
                                final_text = last_msg.content
                        response = final_text
                        client_conn.send(response.encode('utf-8'))
                    print('当前会话结束，等待新连接...')
            except ConnectionResetError:
                print("[!] 客户端强制断开连接")
            except KeyboardInterrupt:
                print("\n[!] 检测到 Ctrl+C，正在关闭服务端...")
            finally:
                client_conn.close()
                print(f"[!] 与 {addr} 的连接已关闭，等待新连接...")
        else:
            while True:
                user_input = input("User > ").strip()
                if user_input.lower() in ["exit", "quit"]: break
                if not user_input: continue
                uput = {"messages": [{"role": "user", "content": user_input}]}

                config: RunnableConfig = {"configurable": {"thread_id": "1"}}
                full_response = ""
                async for message, metadata in agent.astream(uput, config=config, stream_mode="messages"):
                    content = message.content
                    if isinstance(content, str) and content:
                        print(content, end="", flush=True)
                        full_response += content
                    elif isinstance(content, list):
                        for item in content:
                            text = ""
                            if isinstance(item, dict) and "text" in item:
                                text = item["text"]
                            elif hasattr(item, "get"): 
                                text = item.get("text", "")
                            if text:
                                print(text, end="", flush=True)
                                full_response += text
                print('')
    except Exception as e:
        print(f"\n❌ 连接失败: {e}")
        traceback.print_exc()



if __name__ == "__main__":
    asyncio.run(main(True))