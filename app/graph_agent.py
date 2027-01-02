"""Day 15：在现有 FundPilot 项目中，用 LangGraph 组织查询与 RAG 节点。"""

import re

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

from .tools import lookup_fund, search_fund_documents
from .rag import validate_citations


# 1. 定义共享状态
class AgentState(TypedDict, total=False):
    question: str
    fund_code: str | None
    tool_result: dict | None
    answer: str
    status: str

    # RAG 状态
    rag_result: dict
    fee_name: str
    supporting_evidence: list


# 2. 提取基金代码节点
def extract_fund_code(state: AgentState):
    print("执行节点：提取基金代码")

    codes = list(dict.fromkeys(
        re.findall(r"F\d{3}(?!\d)", state["question"].upper())
    ))

    return {
        "fund_code": codes[0] if len(codes) == 1 else None
    }


# 3. 条件路由函数
def route_input(state: AgentState):
    if not state.get("fund_code"):
        return "clarify"

    question = state["question"]

    if "管理费" in question or "托管费" in question:
        return "retrieve_fee"

    # 当前教学版本仅支持基金名称及单项费率查询
    return "query_fund"


# 4. 查询基金节点
def query_fund(state: AgentState):
    print("执行节点：查询基金")

    result = lookup_fund(state["fund_code"])

    return {
        "tool_result": result
    }


# 5. 生成基金名称回答节点
def generate_answer(state: AgentState):
    print("执行节点：生成基金名称回答")

    result = state.get("tool_result")

    if result is None:
        return {
            "answer": "未找到该基金。",
            "status": "FUND_NOT_FOUND"
        }

    return {
        "answer": result["fund_name"],
        "status": "SUCCESS"
    }


# 6. 澄清节点
def clarify(state: AgentState):
    print("执行节点：要求用户补充")

    return {
        "answer": "请提供一个基金代码。",
        "status": "NEEDS_CLARIFICATION"
    }


# 7. RAG 检索节点
def retrieve_fee(state: AgentState):
    print("执行节点：检索基金费率")

    question = state["question"]
    fee_names = [
        name
        for name in ["管理费", "托管费"]
        if name in question
    ]

    if len(fee_names) != 1:
        return {
            "rag_result": {
                "status": "NEEDS_CLARIFICATION",
                "message": "请明确查询管理费或托管费其中一项。"
            },
            "supporting_evidence": []
        }

    fee_name = fee_names[0]

    # 明确版本号优先；否则历史查询交给已有工具处理。
    versions = list(dict.fromkeys(
        re.findall(r"v\d+", question.lower())
    ))

    if len(versions) > 1:
        return {
            "fee_name": fee_name,
            "rag_result": {
                "status": "NEEDS_CLARIFICATION",
                "message": "请明确要查询的一个文档版本。"
            },
            "supporting_evidence": []
        }

    version = None

    if versions:
        version = versions[0]
    elif any(word in question for word in ["老版", "旧版", "历史版本"]):
        version = "historical"

    # 复用 Day 14 的文档检索工具
    result = search_fund_documents(
        fund_code=state["fund_code"],
        query=question,
        version=version,
        fee_name=fee_name
    )

    return {
        "fee_name": fee_name,
        "rag_result": result,
        "supporting_evidence": result.get("supporting_evidence", [])
    }


# 8. 生成费率回答节点
def generate_fee_answer(state: AgentState):
    print("执行节点：生成费率回答")

    result = state["rag_result"]
    status = result["status"]
    fund_code = state["fund_code"]
    fee_name = state.get("fee_name", "费率")

    if status == "SUCCESS":
        fee_value = result.get("fee_value")
        evidence = state.get("supporting_evidence", [])

        # 成功状态必须有费率和有效证据。
        # 0% 是有效数值，不能用 if not fee_value 判断缺失。
        if fee_value is None or not evidence:
            raise ValueError("费率成功结果缺少数值或有效证据")

        evidence_ids = list(dict.fromkeys(
            chunk["chunk_id"] for chunk in evidence
        ))
        citations = " ".join(
            f"[{chunk_id}]" for chunk_id in evidence_ids
        )

        answer = (
            f"{fund_code} 的{fee_name}年费率为 "
            f"{fee_value}% {citations}。"
        )

        # 复用已有引用校验，不放行非法引用
        validation = validate_citations(answer, evidence)

        if not validation["valid"]:
            raise ValueError("RAG 证据引用校验失败")

    elif status in ("NO_EVIDENCE", "NO_MATCH"):
        # 业务缺项，不是程序异常
        answer = f"未检索到基金 {fund_code} 的{fee_name}相关信息。"

    elif status == "FUND_NOT_FOUND":
        answer = f"未找到基金 {fund_code}，无法查询相关信息。"

    elif status == "VERSION_NOT_FOUND":
        answer = f"基金 {fund_code} 未找到所请求的文档版本。"

    elif status == "VERSION_AMBIGUOUS":
        versions = "、".join(result.get("available_versions", []))
        answer = f"基金 {fund_code} 存在多个历史版本（{versions}），请明确要查询的版本。"

    elif status == "CONFLICT":
        answer = f"基金 {fund_code} 的{fee_name}证据存在冲突，暂无法确认。"

    elif status == "NEEDS_CLARIFICATION":
        answer = result.get("message", "请补充查询条件。")

    else:
        # 未预料的工具状态属于技术异常，不伪装成正常拒答
        raise ValueError(f"未知检索状态：{status}")

    return {
        "answer": answer,
        "status": status
    }


# 9. 创建状态图
builder = StateGraph(AgentState)

# 注册节点
builder.add_node("extract_fund_code", extract_fund_code)
builder.add_node("query_fund", query_fund)
builder.add_node("generate_answer", generate_answer)
builder.add_node("clarify", clarify)
builder.add_node("retrieve_fee", retrieve_fee)
builder.add_node("generate_fee_answer", generate_fee_answer)

# 入口与条件分支
builder.add_edge(START, "extract_fund_code")

builder.add_conditional_edges(
    "extract_fund_code",
    route_input,
    {
        "query_fund": "query_fund",
        "clarify": "clarify",
        "retrieve_fee": "retrieve_fee"
    }
)

# 名称查询分支
builder.add_edge("query_fund", "generate_answer")
builder.add_edge("generate_answer", END)

# 澄清分支
builder.add_edge("clarify", END)

# RAG 费率查询分支
builder.add_edge("retrieve_fee", "generate_fee_answer")
builder.add_edge("generate_fee_answer", END)

# 编译执行图
graph = builder.compile()


# 10. 本地测试入口
if __name__ == "__main__":
    questions = [
        "F001叫什么名字？",
        "它叫什么名字？",
        "F999叫什么名字？",
        "F001管理费是多少？",
        "F001老版管理费是多少？",
        "F001托管费是多少？",
        "F002托管费是多少？",
        "F999管理费是多少？"
    ]

    for question in questions:
        result = graph.invoke({
            "question": question
        })

        print("用户问题：", question)
        print("最终回答：", result["answer"])
        print("业务状态：", result["status"])
        print("最终状态：", result)
        print()
