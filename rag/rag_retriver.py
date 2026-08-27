from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pprint import pprint
import getpass
import os
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import ConfluenceLoader
from langchain_core.vectorstores import InMemoryVectorStore
from bs4 import BeautifulSoup
import requests
from langchain.tools import tool
import asyncio
from utils import utils_tools

vector: InMemoryVectorStore = None


async def gen_doc_vector_store() -> InMemoryVectorStore:
    temp_openai_key = utils_tools.get_yml_config()['api_keys']['gpt-4o']

    URL = "http://wiki.ds.com"
    SPACE_KEYS = ["USD","PIP","OCT"]
    all_docs = []
    for key in SPACE_KEYS:
        loader = ConfluenceLoader(
            url=URL,
            username="huiwentong",
            api_key="123",
            space_key=key,
        )
        docs = loader.load()
        all_docs.extend(docs)

    
    print(f"文档总数: {len(all_docs)}")
    # for i in docs:
    #     print(i.page_content)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=350, chunk_overlap=60, add_start_index=True
    )

    all_splits = text_splitter.split_documents(all_docs)
    for split in all_splits:
        title = split.metadata.get("title", "")
        split.page_content = f"文章标题: {title}\n内容: {split.page_content}"

    embeddings = OpenAIEmbeddings(model='text-embedding-3-large', 
                                  openai_api_base='https://a1.aizex.me/v1', 
                                  openai_api_key=temp_openai_key)
    
    vector_store = InMemoryVectorStore(embeddings)
    ids = await vector_store.aadd_documents(documents=all_splits)
    return vector_store


async def init_vector():
    global vector
    print('开始向量化文档并注册到向量库中...')
    vector = await gen_doc_vector_store()
    print(f"向量库中注册向量完成！")


@tool(response_format="content_and_artifact")
async def retrieve_context(query: str):
    """
    根据查询语句检索相关的十月文化企业内部wiki的上下文。wiki来源是confluence
    """
    global vector
    print(f"正在检索与查询: '{query}' 相关的文档...")
    results =  await vector.asimilarity_search(query, k=3)

    serialized = "\n\n".join(
        (f"Source: {doc.metadata}\nContent: {doc.page_content}")
        for doc in results
    )
    print(f"检索到的相关文档:\n{serialized}")
    return serialized, results


if __name__ == "__main__":
    query = "什么是cfx刷场工具？"
    # asyncio.run(retrieve_context(query))
