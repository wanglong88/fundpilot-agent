# 提供 FastAPI 接口，处理基金问答、运行记录和工具调用详情查询。

import asyncio
import logging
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
from contextlib import suppress
from fastapi.responses import StreamingResponse


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(init_db)
    yield


app = FastAPI(lifespan=lifespan)

class AskRequest(BaseModel):
    message: str = Field(min_length=1)

# 执行 Agent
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

    except Exception:
        logger.exception("处理 /ask 请求时出错")

        raise HTTPException(
            status_code=500,
            detail="系统内部异常"
        )
        
        
        
# 查询历史记录
@app.get("/runs")
async def list_runs():
    return await asyncio.to_thread(select_all_agent_runs)

# 查询运行详情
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
    

import json
from fastapi.responses import StreamingResponse


def format_sse(event: str, data: dict) -> str:
    return (
        f"event: {event}\n"
        f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
    )

@app.post("/ask/stream")
async def ask_stream(request: AskRequest):

    queue = asyncio.Queue()

    # 将事件放入队列
    async def on_event(event_type: str, data: dict):
        await queue.put((event_type, data))

    # 生产者：执行 Agent
    async def producer():
        try:
            result = await execute_agent(
                request.message,
                on_event=on_event
            )

            await on_event(
                "run_completed",
                result
            )

        except Exception as e:
            await on_event(
                "run_failed",
                {
                    "error_type": type(e).__name__,
                    "message": "Agent 执行失败"
                }
            )

        finally:
            # 通知消费者结束
            await queue.put(None)

    # 消费者：读取队列并发送 SSE
    async def event_generator():

        task = asyncio.create_task(producer())

        try:
            while True:
                item = await queue.get()

                if item is None:
                    break

                event_type, data = item

                yield format_sse(event_type, data)

        finally:
            if not task.done():
                task.cancel()

            with suppress(asyncio.CancelledError):
                await task

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
