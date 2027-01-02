# 封装智谱模型的同步和异步调用，提供工具定义并处理异步请求超时与重试。

import os
import asyncio 


from dotenv import load_dotenv
from openai import OpenAI, AsyncOpenAI, APIConnectionError, InternalServerError


load_dotenv()

# 创建智谱客户端
client = OpenAI(
    api_key=os.getenv("MODEL_API_KEY"),
    base_url=os.getenv("MODEL_BASE_URL"),
)
async_client = AsyncOpenAI(
    api_key=os.getenv("MODEL_API_KEY"),
    base_url=os.getenv("MODEL_BASE_URL"),
    max_retries=0
)

def call_model(messages: list[dict]) -> str:
    # TODO：调用大模型 API
  
    completion = client.chat.completions.create(
        model="glm-5.3-flash",
        messages=messages,
        top_p=0.7,
        temperature=0.9
    )
    
    response = completion.choices[0].message.content
    return response
    
    
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_fund",
            "description": "根据基金代码查询基金基本信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "fund_code": {
                        "type": "string",
                        "description": "用户明确提供的基金代码，例如 F001"
                    }
                },
                "required": ["fund_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_fee",
            "description": "根据基金代码查询基金费率",
            "parameters": {
                "type": "object",
                "properties": {
                    "fund_code": {
                        "type": "string",
                        "description": "用户明确提供的基金代码，例如 F001"
                    }
                },
                "required": ["fund_code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_fund_documents",
            "description": (
                "从基金原始文档中检索管理费、托管费、"
                "合同条款、赎回规则及历史版本信息，"
                "返回相关原文及证据编号。"
                "普通基金费率问答优先使用此工具。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "fund_code": {
                        "type": "string",
                        "description": "用户提供的基金代码"
                    },
                    "query": {
                        "type": "string",
                        "description": "需要检索的具体问题"
                    },
                    "version": {
                        "type": "string",
                        "description":  (
                            "文档版本。查询现行版本时不传此参数；"
                            "用户明确指定版本号时传入该版本号，例如v1；"
                            "用户询问老版、旧版或历史版本，"
                            "但未指定具体版本号时，传入historical。"
                            "禁止自行猜测版本号。"
                        )
                    },
                    "fee_name": {
                        "type": "string",
                        "enum": ["管理费", "托管费"],
                        "description": (
                            "查询单项管理费或托管费时务必传入对应名称；"
                            "同时查询两项费率时分别调用本工具；"
                            "非费率问题不传此参数。"
                        )
                    }
                },
                "required": ["fund_code", "query"]
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "compare_fund_fees",
        "description": "根据现行基金文档比较多只基金的同类费率",
        "parameters": {
            "type": "object",
            "properties": {
                "fund_codes": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "需要比较的基金代码列表"
                },
                "fee_name": {
                    "type": "string",
                    "enum": ["管理费", "托管费"],
                    "description": "需要比较的费率类型"
                }
            },
            "required": ["fund_codes", "fee_name"],
            "additionalProperties": False
        }
    }
}
]

# 调用大模型，提供工具定义
def call_model_with_tools(messages: list[dict]):
    completion = client.chat.completions.create(
        model="glm-5.3-flash",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        extra_body={
            "thinking": {
                "type": "enabled",
                "clear_thinking": False
            }
        }
    )

    return completion.choices[0].message

# 异步调用大模型，提供工具定义
async def call_model_with_tools_async(messages):
    
    max_retries = 1

    for attempt in range(max_retries + 1):
        try:
            # 为异步任务设置等待时间限制。
            completion = await asyncio.wait_for( 
                async_client.chat.completions.create(
                    model="glm-5.3-flash",
                    messages=messages,
                    tools=TOOLS,
                    tool_choice="auto",
                    extra_body={
                        "thinking": {
                            "type": "enabled",
                            "clear_thinking": False
                        }
                    }
                ),
                timeout=60
            )
            
    
            return completion.choices[0].message
        except (
            asyncio.TimeoutError,
            APIConnectionError,
            InternalServerError
        ) as e:

            if attempt == max_retries:
                raise

            print(f"模型请求失败，准备重试：{type(e).__name__}")
            # 当前任务挂起1秒，等待重试
            await asyncio.sleep(1)