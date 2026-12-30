# 管理任务生命周期，包括创建任务、执行 Agent、统计耗时、更新运行状态

import asyncio
import time

from uuid import uuid4

from .agent import run_agent_async
from .database import create_run, finish_run, init_db
from .events import EventEmitter, emit_event

# 生成 run_id、创建记录、统计耗时、更新状态
async def execute_agent(user_input: str, on_event: EventEmitter | None = None) -> dict:

    # TODO 1：生成唯一的 run_id
    run_id = str(uuid4())

    # TODO 2：记录开始时间
    start_time = time.perf_counter()

    # TODO 3：创建运行记录
    # asyncio.to_thread()将同步阻塞操作放到工作线程执行，避免阻塞异步事件循环
    await asyncio.to_thread(
        create_run,
        run_id,
        user_input
    )
    # 发送运行开始事件
    await emit_event(
        on_event,
        "run_started",
        run_id=run_id,
        status="running"
    )

    try:
        # TODO 4：执行 Agent
        answer = await run_agent_async(user_input, run_id, on_event)

        # TODO 5：计算执行耗时（毫秒）
        duration_ms = int((time.perf_counter() - start_time) * 1000)

        # TODO 6：更新运行状态为 success
        await asyncio.to_thread(
            finish_run,
            run_id,
            status="success",
            answer=answer,
            duration_ms=duration_ms,
        )

        # TODO 7：返回结果
        return {
            "run_id": run_id,
            "answer": answer
        }

    except Exception as e:

        # TODO 7：计算执行耗时
        duration_ms = int((time.perf_counter() - start_time) * 1000)

        # TODO 8：更新运行状态为 failed
        # 记录异常类型 type(e).__name__
        error_type = type(e).__name__

        # TODO 9：更新运行状态为 failed
        await asyncio.to_thread(
            finish_run,
            run_id,
            status="failed",
            answer=None,
            duration_ms=duration_ms,
            error_type=error_type,
        )

        # TODO 10：重新抛出异常
        raise

if __name__ == "__main__":
    init_db()
    # print(asyncio.run(execute_agent("查询 F001 基金名称及管理费")))
