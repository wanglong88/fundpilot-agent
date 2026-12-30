# 调用模型识别用户的基金查询意图，提取基金代码并校验识别结果。

from pydantic import ValidationError

from .llm import call_model
from .schemas import IntentResult

# 业务规则
# - 只能提取用户明确提供的基金代码，不能编造。
# - 查询基金或基金费率时，如果缺少基金代码，将 fund_code 设为 null，并记录缺失字段。
# - 其他意图无需基金代码时，missing_fields 返回空列表。
# - 模型输出格式错误时，需要捕获并明确报告异常。


class IntentOutputError(ValueError):
    """模型输出无法解析为意图结果。"""


def recognize_intent(user_input: str) -> IntentResult:
    # TODO 1：构建系统 Prompt 和用户消息
    system_prompt = """
    你是一个专业的基金智能助手，你的任务是识别用户输入的意图。
    只返回一个 JSON 对象，不要添加 Markdown 或说明。对象包含以下字段：
    intent：查询基金用 "query_fund"，查询手续费或费率用 "query_fee"，其他用 "other"。
    fund_code：只提取用户明确提供的基金代码，否则返回 null。
    missing_fields：查询基金或费率但缺少基金代码时返回 ["fund_code"]，其他情况返回 []。
    """
    user_message = {"role": "user", "content": user_input}
    messages = [{"role": "system", "content": system_prompt}, user_message]

    # TODO 2：调用大模型
    response = call_model(messages)

    try:
        return IntentResult.model_validate_json(response)
    except ValidationError as exc:
        details = []
        for error in exc.errors(include_input=False, include_url=False):
            field = ".".join(map(str, error["loc"])) or "输出"
            details.append(f"{field}（{error['msg']}）")
        raise IntentOutputError(f"模型输出格式错误：{'、'.join(details)}") from exc
