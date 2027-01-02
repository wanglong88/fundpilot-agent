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

# 检索基金文档
def search_fund_documents(
    fund_code: str,
    query: str,
    version: str | None = None,
    fee_name: str | None = None
) -> dict:

    if fund_code not in FUNDS:
        return {
            "status": "FUND_NOT_FOUND",
            "data": []
        }

    # 按基金代码筛选文档
    fund_chunks = [
        chunk for chunk in chunks
        if chunk["fund_code"] == fund_code
    ]

    # 处理用户未明确指定版本号的历史查询
    if version == "historical":

        historical_versions = sorted({
            chunk["version"]
            for chunk in fund_chunks
            if not chunk["is_current"]
        })

        if len(historical_versions) == 0:
            return {
                "status": "VERSION_NOT_FOUND",
                "data": []
            }

        if len(historical_versions) > 1:
            return {
                "status": "VERSION_AMBIGUOUS",
                "available_versions": historical_versions,
                "data": []
            }

        version = historical_versions[0]

    # 检查对应文档版本是否存在
    version_chunks = [
        chunk for chunk in fund_chunks
        if (
            chunk["is_current"] if version is None
            else chunk["version"] == version
        )
    ]

    if not version_chunks:
        return {
            "status": "VERSION_NOT_FOUND",
            "data": []
        }

    # 复用已有语义检索能力
    results = semantic_search(
        get_rag_index(),
        query=query,
        fund_code=fund_code,
        version=version,
        top_k=3
    )

    # 模型未传 fee_name 时，兼容原调用方式。
    # 只有明确出现一种费率名称时才自动识别，避免擅自猜测。
    if fee_name is None:
        fee_names = [name for name in ("管理费", "托管费") if name in query]
        if len(fee_names) == 1:
            fee_name = fee_names[0]

    # 非费率问题沿用原来的语义检索结果。
    if fee_name is None:
        return {
            "status": "SUCCESS" if results else "NO_MATCH",
            "data": results
        }

    # 检索候选和能够直接支持费率结论的证据是两回事。
    # data 保留全部候选，供运行日志与评估器使用。
    if not results:
        return {
            "status": "NO_MATCH",
            "fee_name": fee_name,
            "data": [],
            "supporting_evidence": []
        }

    fee_result = extract_fee({"data": results}, fee_name)

    if fee_result["status"] != "SUCCESS":
        return {
            "status": fee_result["status"],
            "fee_name": fee_name,
            "data": results,
            "supporting_evidence": []
        }

    evidence_ids = {
        chunk["chunk_id"] for chunk in fee_result["evidence"]
    }

    return {
        "status": "SUCCESS",
        "fee_name": fee_name,
        "fee_value": str(fee_result["value"]),
        "data": results,
        "supporting_evidence": [
            chunk for chunk in results
            if chunk["chunk_id"] in evidence_ids
        ]
    }

# 检索基金文档证据
def retrieve_fund_evidence(
    fund_codes: list[str],
    query: str
) -> dict:

    results = {}

    for fund_code in fund_codes:

        results[fund_code] = search_fund_documents(
            fund_code=fund_code,
            query=query
        )

    return results



import re
from decimal import Decimal

# 从检索结果中提取费率
def extract_fee(retrieval_result, fee_name):
    pattern = rf"{re.escape(fee_name)}年费率为\s*(\d+(?:\.\d+)?)\s*%"

    matches = []

    for chunk in retrieval_result.get("data", []):
        for match in re.finditer(pattern, chunk["content"]):

            matches.append({
                "value": Decimal(match.group(1)),
                "chunk_id": chunk["chunk_id"],
                "fund_code": chunk["fund_code"],
                "version": chunk["version"],
                "content": chunk["content"]
            })

    if not matches:
        return {
            "status": "NO_EVIDENCE",
            "value": None,
            "evidence": []
        }

    values = {item["value"] for item in matches}

    if len(values) > 1:
        return {
            "status": "CONFLICT",
            "value": None,
            "evidence": matches
        }

    return {
        "status": "SUCCESS",
        "value": matches[0]["value"],
        "evidence": matches
    }

# 对比基金费率
def compare_fund_fees(fund_codes: list[str], fee_name: str):
    fund_codes = list(dict.fromkeys(fund_codes))

    if len(fund_codes) < 2:
        return {"status": "INVALID_ARGUMENT"}

    retrieval_results = retrieve_fund_evidence(
        fund_codes, fee_name
    )

    fees = {}

    for fund_code, evidence in retrieval_results.items():
        if evidence["status"] not in ("SUCCESS", "CONFLICT"):
            fees[fund_code] = {
                "status": evidence["status"],
                "value": None,
                "evidence": []
            }
        else:
            fees[fund_code] = extract_fee(evidence, fee_name)

    # 判断是否所有基金都有有效费率
    if any(fee["status"] != "SUCCESS" for fee in fees.values()):
        return {
            "status": "INSUFFICIENT_EVIDENCE",
            "fees": fees
        }

    # 提取费率数值
    values = {
        code: fee["value"]
        for code, fee in fees.items()
    }

    lowest = min(values.values())
    highest = max(values.values())

    lowest_funds = [
        code
        for code, value in values.items()
        if value == lowest
    ]

    return {
        "status": "SUCCESS",
        "fees": fees,
        "lowest_funds": lowest_funds,
        "difference": highest - lowest
    }

if __name__ == "__main__":
    
    result = compare_fund_fees(
        ["F001", "F002"],
        "托管费"
    )

    print(result)
