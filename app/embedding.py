# 文本向量化

import os

from functools import lru_cache
from dotenv import load_dotenv
from openai import OpenAI


EMBEDDING_MODEL = "BAAI/bge-m3"

# lru_cache函数结果缓存，这里用于复用客户端实例
@lru_cache(maxsize=1)
def get_embedding_client():
    load_dotenv()

    return OpenAI(
        api_key=os.environ["SILICONFLOW_API_KEY"],
        base_url="https://api.siliconflow.cn/v1"
    )


def get_embedding(text):
    client = get_embedding_client()

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
        encoding_format="float"
    )

    return response.data[0].embedding