import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from openai import (
    APITimeoutError,
    APIConnectionError,
    InternalServerError,
    BadRequestError
)

from .agent import run_agent_async

app = FastAPI()

class AskRequest(BaseModel):
    message: str = Field(min_length=1)

@app.post("/ask")
async def ask(request: AskRequest):
    try:
        result = await run_agent_async(request.message)
        return {"answer": result}

    except (asyncio.TimeoutError, APITimeoutError):
        raise HTTPException(
            status_code=504,
            detail="模型请求超时，请稍后重试"
        )

    except (APIConnectionError, InternalServerError):
        raise HTTPException(
            status_code=503,
            detail="模型服务暂时不可用"
        )

    except BadRequestError:
        raise HTTPException(
            status_code=502,
            detail="模型请求异常"
        )

    except Exception as e:
        print(f"处理请求时出错: {type(e).__name__}")

        raise HTTPException(
            status_code=500,
            detail="系统内部异常"
        )