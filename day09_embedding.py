import math
import os

from dotenv import load_dotenv
from openai import APIStatusError, OpenAI

from day08_rag import chunks

load_dotenv()


client = OpenAI(
    api_key=os.environ["SILICONFLOW_API_KEY"],
    base_url="https://api.siliconflow.cn/v1"
)

EMBEDDING_MODEL = "BAAI/bge-m3"

# 第一步：调用 Embedding API 获取向量
def get_embedding(text):
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
        encoding_format="float",
    )
    # print('看看看：',response)
    return response.data[0].embedding

# 第二步：计算余弦相似度
def cosine_similarity(a, b):
    if len(a) != len(b):
        raise ValueError("向量维度必须一致")

    dot_product = sum(x * y for x, y in zip(a, b))

    norm_a = math.sqrt(sum(x ** 2 for x in a))
    norm_b = math.sqrt(sum(y ** 2 for y in b))

    if norm_a == 0 or norm_b == 0:
        raise ValueError("不能计算零向量的余弦相似度")

    return dot_product / (norm_a * norm_b)

# 第二步：对文档进行向量化
def build_index(chunks):
    indexed_chunks = []

    for chunk in chunks:
        indexed_chunks.append({
            **chunk,
            "embedding": get_embedding(chunk["content"])
        })

    return indexed_chunks


# 第三步：实现语义检索
def semantic_search(
  indexed_chunks, 
  query, 
  fund_code,
  version=None, 
  top_k=3
  ):

    # 1. 元数据过滤
    candidates = [
        chunk for chunk in indexed_chunks
        if chunk["fund_code"] == fund_code
        and (
            chunk["is_current"] if version is None
            else chunk["version"] == version
        )
    ]

    if not candidates:
        return []

    # 2. 用户问题向量化
    query_vector = get_embedding(query)

    # 3. 计算相似度
    results = []

    for chunk in candidates:
        score = cosine_similarity(
            query_vector,
            chunk["embedding"]
        )

        results.append({
            "chunk_id": chunk["chunk_id"],
            "fund_code": chunk["fund_code"],
            "version": chunk["version"],
            "content": chunk["content"],
            "score": score
        })

    # 4. 按相似度从高到低排序
    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    # 5. 返回前 K 条
    return results[:top_k]



if __name__ == "__main__":
    try:
        
        queries = [
            "管理费是多少？",
            "管理费？",
            "每年需要支付多少管理费用？",
            "什么时候可以申请赎回？"
        ]

        indexed_chunks = build_index(chunks)

        for query in queries:
            print("\n用户问题：", query)

            results = semantic_search(
                indexed_chunks,
                query=query,
                fund_code="F001",
                top_k=2
            )

            for result in results:
                print(result)
        
    except APIStatusError as exc:
        if exc.status_code == 401:
            raise SystemExit("OpenAI API 验证失败，请检查 OPENAI_API_KEY。") from None
        if exc.code == "insufficient_quota" or exc.type == "insufficient_quota":
            raise SystemExit("OpenAI API 额度不足，请检查 API 项目的账单和额度。") from None
        if exc.status_code == 429:
            raise SystemExit("OpenAI API 返回 HTTP 429，请检查 API 额度和请求频率。") from None
        raise

    # for result in results:
    #     print('相似度：',result)
