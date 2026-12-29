import asyncio
from functools import partial
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from pydantic import ValidationError

from app import agent, service, database


def test_tool_validation_error(tmp_path, monkeypatch):

    # 1. 创建临时数据库
    db_path = tmp_path / "test.db"
    database.init_db(db_path)

    # 2. 让数据库操作指向临时数据库
    monkeypatch.setattr(
        service,
        "create_run",
        partial(database.create_run, db_path=db_path)
    )

    monkeypatch.setattr(
        service,
        "finish_run",
        partial(database.finish_run, db_path=db_path)
    )

    monkeypatch.setattr(
        agent,
        "record_tool_event",
        partial(database.record_tool_event, db_path=db_path)
    )

    # 3. 模拟模型返回错误的工具参数
    tool_call = SimpleNamespace(
        id="call_001",
        function=SimpleNamespace(
            name="lookup_fund",
            arguments="{}"
        )
    )

    response = Mock()
    response.content = None
    response.tool_calls = [tool_call]
    response.model_dump.return_value = {
        "role": "assistant"
    }

    # 4. 替换真实模型调用
    monkeypatch.setattr(
        agent,
        "call_model_with_tools_async",
        AsyncMock(return_value=response)
    )

    # 5. 验证是否抛出了参数校验异常
    with pytest.raises(ValidationError):
        asyncio.run(
            service.execute_agent("查询基金信息")
        )

    # 6. 验证 Agent 运行记录
    runs = database.select_all_agent_runs(db_path)

    assert len(runs) == 1
    assert runs[0]["status"] == "failed"
    assert runs[0]["error_type"] == "ValidationError"

    # 7. 验证工具调用记录
    run_id = runs[0]["run_id"]

    events = database.get_tool_events(run_id, db_path)

    assert len(events) == 1
    assert events[0]["tool_name"] == "lookup_fund"
    assert events[0]["status"] == "failed"