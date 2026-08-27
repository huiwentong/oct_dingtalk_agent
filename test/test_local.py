from langchain_ollama import ChatOllama  # pip install langchain-ollama
from langchain.messages import HumanMessage, AIMessage, SystemMessage

basic_model = ChatOllama(
    model="qwen3.5:35b",
    base_url="http://192.168.76.25:11434",
    num_predict=1000,
    # timeout=30,
)

sys_mess = SystemMessage(content='你是一个制片智能助理，回复简洁，避免无用的寒暄文字，尽可能的精简你的回复')
human_message = HumanMessage(content='为什么鹦鹉会说话？')
message = [sys_mess, human_message] 

response = basic_model.invoke(message)
print(type(response))
print(response.usage_metadata)
print(response)
