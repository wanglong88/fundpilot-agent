# 提供按基金代码查询示例基金信息和费率的工具。

from functools import lru_cache

from .rag import chunks, build_index, semantic_search

FUNDS = {
    "F001": {
        "fund_code": "F001",
        "fund_name": "青禾示例一号"
    },
    "F002": {
        "fund_code": "F002",
        "fund_name": "远山示例二号"
    }
}

FEES = {
    "F001": {
        "management_fee": "0.60%",
        "custody_fee": "0.10%"
    },
    "F002": {
        "management_fee": "0.40%",
        "custody_fee": None
    }
}


def lookup_fund(fund_code: str) -> dict | None:
    # TODO：根据基金代码查询基金信息
    return FUNDS.get(fund_code)
    # return FUNDS[fund_code]
    
    
def get_fee(fund_code: str) -> dict | None:
    return FEES.get(fund_code)


# 为什么给索引函数增加 lru_cache？
# 避免每次调用检索工具时，都重新对文档进行向量化。

# 当前使用的是进程内缓存，程序重启后需要重新构建索引，后续再学习向量持久化。

@lru_cache(maxsize=1)
def get_rag_index():
    return build_index(chunks)


def search_fund_documents(
    fund_code: str,
    query: str,
    version: str | None = None
) -> dict:

    if fund_code not in FUNDS:
        return {
            "status": "FUND_NOT_FOUND",
            "data": []
        }

    # 获取文档向量索引
    indexed_chunks = get_rag_index()
    print('indexed_chunks:',indexed_chunks)
    # 执行语义检索
    results = semantic_search(
        indexed_chunks,
        query=query,
        fund_code=fund_code,
        version=version,
        top_k=3
    )

    return {
        "status": "SUCCESS" if results else "NO_MATCH",
        "data": results
    }