from unittest.mock import Mock, patch
from types import SimpleNamespace

from app.agent import run_agent2, TOOL_REGISTRY

# 1. 模拟工具调用请求
tool_call = SimpleNamespace(
    id="mock_call_001",
    function=SimpleNamespace(
        name="lookup_fund",
        arguments='{"fund_code": "F001"}'
    )
)

# 2. 模拟模型响应
mock_response = Mock()
mock_response.content = ""
mock_response.tool_calls = [tool_call]

mock_response.model_dump.return_value = {
    "role": "assistant",
    "tool_calls": [
        {
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments
            }
        }
    ]
}

# 3. 模拟工具执行
mock_tool = Mock(return_value={"fund_code": "F001"})

# 4. 替换真实模型和工具
with patch(
    "app.agent.call_model_with_tools",
    return_value=mock_response
) as mock_model:
    with patch.dict(
        TOOL_REGISTRY, {"lookup_fund": mock_tool}
    ):
        result = run_agent2("查询 F001 基金")

# 5. 验证执行结果
print("最终结果:", result)
print("模型请求次数:", mock_model.call_count)
print("工具执行次数:", mock_tool.call_count)

assert mock_model.call_count == 4
assert mock_tool.call_count == 3
assert result == "已达到最大工具调用轮数，任务未完成"

print("测试通过")