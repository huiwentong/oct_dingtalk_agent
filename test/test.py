import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver


basic_model = ChatOpenAI(
    model='gpt-4o',
    api_key='sk-SgtD9AQRkeubduPSd0pKcRWyNHOXwKhw32PvzJfPGjXP1r8C',
    base_url='https://a1.aizex.me/v1',
    max_tokens=1000,
    timeout=30
)


async def read_input(prompt: str) -> str:
    """在 asyncio 中异步读取用户输入（不阻塞事件循环）。"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: input(prompt))


async def main():
    client = MultiServerMCPClient(
        {
            "math": {
                "transport": "stdio",
                "command": "python",
                "args": ["math_server.py"],
            }
        }
    )

    # tools = await client.get_tools()
    # 使用 LangGraph 的 checkpointer 作为记忆：按 thread_id 持久化对话状态，无需手写列表/字典
    checkpointer = InMemorySaver()
    agent = create_agent(
        model=basic_model,
        checkpointer=checkpointer,
    )

    # 同一 thread_id 下多轮对话由 checkpointer 自动维护历史
    config = {"configurable": {"thread_id": "session-1"}}

    print("已连接数学 MCP 服务器（已开启对话记忆）。输入问题后回车获取结果，输入 exit 或 quit 退出。\n")

    while True:
        try:
            user_input = (await read_input("You: ")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            print("再见。")
            break

        try:
            response = await agent.ainvoke(
                {"messages": [{"role": "user", "content": user_input}]},
                config=config,
            )
            # 从 checkpointer 维护的状态中取最后一条助手消息
            messages = response.get("messages", [])
            last = messages[-1] if messages else None
            if last is not None and hasattr(last, "content"):
                print("Agent:", last.content, "\n")
            elif isinstance(last, dict):
                print("Agent:", last.get("content", last), "\n")
            else:
                print("Agent:", response, "\n")
        except Exception as e:
            print("错误:", e, "\n")


if __name__ == "__main__":
    asyncio.run(main())