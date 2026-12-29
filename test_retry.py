import asyncio
import httpx

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from openai import APIConnectionError, BadRequestError, InternalServerError

from app.llm import call_model_with_tools_async

# 模拟正常的模型响应
success_response = SimpleNamespace(
    choices=[
        SimpleNamespace(
            message=SimpleNamespace(content="模拟请求成功")
        )
    ]
)

# 模拟 HTTP 请求对象，仅用于构造异常
request = httpx.Request(
    "POST", "https://example.invalid"
)

# 定义通用测试方法
async def test_case(name, responses, expected_calls, expected_error=None):

    print(f"\n===== {name} =====")

    with patch(
        "app.llm.async_client.chat.completions.create",
        new_callable=AsyncMock
    ) as mock_api:

        mock_api.side_effect = responses

        try:
            result = await call_model_with_tools_async([
                {"role": "user", "content": "查询 F001"}
            ])

            assert expected_error is None
            print("最终结果:", result.content)

        except Exception as e:
            if expected_error is None or not isinstance(e, expected_error):
                raise

            print("捕获异常:", type(e).__name__)

        print("请求次数:", mock_api.await_count)

        assert mock_api.await_count == expected_calls

        print("测试通过")


async def main():

    # 场景1：首次请求成功
    await test_case(
        "正常请求",
        [success_response],
        1
    )

    # 场景2：首次超时，重试成功
    await test_case(
        "超时后重试成功",
        [asyncio.TimeoutError(), success_response],
        2
    )

    # 场景3：两次请求均超时
    await test_case(
        "持续超时",
        [asyncio.TimeoutError(), asyncio.TimeoutError()],
        2,
        asyncio.TimeoutError
    )

    # 场景4：网络连接异常
    await test_case(
        "网络异常后重试成功",
        [APIConnectionError(request=request), success_response],
        2
    )

    # 场景5：请求参数错误
    await test_case(
        "请求参数错误",
        [
            BadRequestError(
                "参数错误",
                response=httpx.Response(400, request=request),
                body=None
            )
        ],
        1,
        BadRequestError
    )

    # 场景6：模型服务端异常
    await test_case(
        "服务端异常后重试成功",
        [
            InternalServerError(
                "服务暂时不可用",
                response=httpx.Response(503, request=request),
                body=None
            ),
            success_response
        ],
        2
    )


asyncio.run(main())