import json

from .llm import call_model_with_tools
import app.tools as tools


def run_agent(user_input: str) -> str:
    # TODO 1：初始化 messages
    messages = [{"role": "user", "content": user_input}]
    

    # TODO 2：调用大模型，提供工具定义
    response = call_model_with_tools(messages)
    print('模型回复1:', response.content)
    print('工具调用1:', response.tool_calls)
    
    
    

    # TODO 3：判断是否存在 tool_calls
    if not response.tool_calls:
        return response.content
    
    # TODO 4：解析并校验工具参数
    tool_call = response.tool_calls[0]
    tool_name = tool_call.function.name
    tool_args = json.loads(tool_call.function.arguments)
    # print('工具名称:', tool_name)
    # print('工具参数:', tool_args)
    
    # TODO 5：执行工具
    if tool_name == "lookup_fund":
        
        fund_info = tools.lookup_fund(tool_args["fund_code"])
        
    else:
        raise ValueError(f"未知工具 {tool_name}")

    # TODO 6：将模型调用消息及工具结果加入 messages
    messages.append(response.model_dump(exclude_none=True))
    print('模型回复2:', response.model_dump(exclude_none=True))
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(fund_info, ensure_ascii=False)
    })
    # TODO 7：再次调用模型，返回最终回答
    response = call_model_with_tools(messages)
    print('最终消息:', messages)
    print('最终回复:', response.model_dump(exclude_none=False))
    if response.tool_calls:
        raise ValueError("暂不支持多轮工具调用")
    return response.content