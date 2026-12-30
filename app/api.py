# 提供 FastAPI 接口，处理基金问答、运行记录和工具调用详情查询。

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from openai import (
    APITimeoutError,
    APIConnectionError,
    InternalServerError,
    BadRequestError
)

from .agent import run_agent_async
from .database import get_run, get_tool_events, init_db, select_all_agent_runs
from .service import execute_agent


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(init_db)
    yield


app = FastAPI(lifespan=lifespan)

class AskRequest(BaseModel):
    message: str = Field(min_length=1)

@app.post("/ask")
async def ask(request: AskRequest):
    try:
        result = await execute_agent(request.message)
        return result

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
        
        
        
        
@app.get("/runs")
async def list_runs():
    return await asyncio.to_thread(select_all_agent_runs)


@app.get("/runs/{run_id}")
async def run_detail(run_id: str):

    # TODO 1：查询 Agent 运行记录
    run = await asyncio.to_thread(get_run, run_id)
    # TODO 2：如果不存在，返回 HTTP 404
    if not run:
        raise HTTPException(
            status_code=404,
            detail="运行记录不存在"
        )
    
    # TODO 3：根据 run_id 查询工具调用记录
    tool_events = await asyncio.to_thread(get_tool_events, run_id)
    
    # TODO 4：返回运行详情和工具调用记录
    return {
        "run": run,
        "tool_events": tool_events
    }
    
