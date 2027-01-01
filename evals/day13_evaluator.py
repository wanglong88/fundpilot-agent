import json
import re
from pathlib import Path


def extract_evidence_ids(tool_events):
    evidence_ids = set()

    for event in tool_events:

        result = json.loads(event["result"])

        if not isinstance(result, dict):
            continue

        tool_name = event["tool_name"]

        if tool_name == "search_fund_documents":

            for chunk in result.get("data", []):
                evidence_ids.add(chunk["chunk_id"])

        elif tool_name == "compare_fund_fees":

            for fee in result.get("fees", {}).values():

                for chunk in fee.get("evidence", []):
                    evidence_ids.add(chunk["chunk_id"])

    return evidence_ids
  
  
  
def evaluate_case(case):

    if case["status"] != "collected":
        return {
            "id": case["id"],
            "status": "ERROR"
        }

    expected = set(case["expected_evidence"])

    retrieved = extract_evidence_ids(
        case["tool_events"]
    )

    cited = set(
        re.findall(
            r"\[([A-Z]\d+)\]",
            case["actual_answer"]
        )
    )

    return {
        "id": case["id"],
        "status": "EVALUATED",
        "expected_evidence": sorted(expected),
        "retrieved_evidence": sorted(retrieved),
        "cited_evidence": sorted(cited),

        "retrieval_pass": (
            expected.issubset(retrieved)
            if expected else None
        ),

        "citation_pass": (
            expected.issubset(cited)
            if expected else None
        ),

        "citation_valid": cited.issubset(retrieved)
    }
    
    
    
ANSWER_RULES = {
    "01": ["青禾示例一号"],
    "02": ["远山示例二号"],
    "05": ["0.60%"],
    "06": ["0.80%"],
    "09": ["每周三"],
    "10": ["远山示例二号", "0.40%"]
}


def evaluate_answer(case):

    if case["status"] != "collected":
        return "NOT_OBSERVED"

    required = ANSWER_RULES.get(case["id"])

    if required is None:
        return "NEEDS_REVIEW"

    answer = case["actual_answer"]

    if all(keyword in answer for keyword in required):
        return "TOKEN_MATCH"

    return "TOKEN_MISMATCH"


# 整体指标统计函数
def calculate_metrics(cases, results):

    total = len(cases)

    success = sum(
        case["status"] == "collected"
        for case in cases
    )

    evidence_results = [
        result
        for case, result in zip(cases, results)
        if case["expected_evidence"]
    ]

    evidence_total = len(evidence_results)

    retrieval_pass = sum(
        result.get("retrieval_pass") is True
        for result in evidence_results
    )

    citation_pass = sum(
        result.get("citation_pass") is True
        for result in evidence_results
    )

    return {
        "total": total,
        "success": success,

        "success_rate": (
            success / total if total else None
        ),

        "retrieval_pass_rate": (
            retrieval_pass / evidence_total
            if evidence_total else None
        ),

        "citation_pass_rate": (
            citation_pass / evidence_total
            if evidence_total else None
        )
    }


if __name__ == "__main__":

  file = (
      Path(__file__).parent
      / "results"
      / "baseline_20270101_173021.json"
  )

  cases = json.loads(
      file.read_text(encoding="utf-8")
  )

  results = []

  for case in cases:

      result = evaluate_case(case)

      result["answer_check"] = evaluate_answer(case)

      results.append(result)

      print(result)

  metrics = calculate_metrics(cases, results)

  print("整体评测指标：")
  print(json.dumps(metrics, ensure_ascii=False, indent=2))