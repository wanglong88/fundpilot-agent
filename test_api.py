import asyncio
import httpx

from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from openai import APIConnectionError, BadRequestError

from app.api import app

client = TestClient(app)

request = httpx.Request(
    "POST", "https://example.invalid"
)


def test_case(name, expected_status, error=None, message="查询 F001"):

    print(f"\n===== {name} =====")

    with patch(
        "app.api.run_agent_async",
        new_callable=AsyncMock
    ) as mock_agent:

        mock_agent.return_value = "模拟查询成功"
        mock_agent.side_effect = error

        response = client.post(
            "/ask",
            json={"message": message}
        )

        print("HTTP 状态码:", response.status_code)
        print("响应内容:", response.json())

        assert response.status_code == expected_status

        print("测试通过")


# 1. 正常请求
test_case("正常请求", 200)

# 2. 用户参数错误
test_case("空字符串", 422, message="")

# 3. 模型超时
test_case(
    "模型超时", 504,
    asyncio.TimeoutError()
)

# 4. 模型连接失败
test_case(
    "模型服务不可用", 503,
    APIConnectionError(request=request)
)

# 5. 模型请求参数错误
test_case(
    "模型请求异常", 502,
    BadRequestError(
        "参数错误",
        response=httpx.Response(400, request=request),
        body=None
    )
)

# 6. 程序内部异常
test_case(
    "系统内部异常", 500,
    ValueError("模拟程序异常")
)