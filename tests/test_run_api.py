import json
from functools import partial
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app import agent, api, database, rag, service, tools


def test_runs_on_fresh_database(tmp_path, monkeypatch):
    db_path = tmp_path / "fundpilot.db"
    monkeypatch.setattr(api, "init_db", partial(database.init_db, db_path=db_path))
    monkeypatch.setattr(
        api, "select_all_agent_runs", partial(database.select_all_agent_runs, db_path=db_path)
    )
    monkeypatch.setattr(api, "get_run", partial(database.get_run, db_path=db_path))
    monkeypatch.setattr(
        api, "get_tool_events", partial(database.get_tool_events, db_path=db_path)
    )

    with TestClient(api.app) as client:
        empty_runs = client.get("/runs")
        assert empty_runs.status_code == 200
        assert empty_runs.json() == []
        assert client.get("/runs/missing").status_code == 404

        run_id = "test-run"
        database.create_run(run_id, "查询 F001", db_path=db_path)
        database.record_tool_event(
            run_id, 1, "test-call", "lookup_fund", '{"fund_code": "F001"}', "{}", "success",
            db_path=db_path,
        )

        runs = client.get("/runs")
        detail = client.get(f"/runs/{run_id}")
        assert runs.status_code == 200
        assert detail.status_code == 200
        assert [run["run_id"] for run in runs.json()] == [run_id]
        assert detail.json()["run"] == runs.json()[0]
        assert [event["tool_name"] for event in detail.json()["tool_events"]] == ["lookup_fund"]


@pytest.mark.parametrize("route, search_first", [("/ask/stream", True), ("/ask", False)])
def test_document_search_validates_citations(tmp_path, monkeypatch, route, search_first):
    db_path = tmp_path / "fundpilot.db"
    database.init_db(db_path)
    monkeypatch.setattr(service, "create_run", partial(database.create_run, db_path=db_path))
    monkeypatch.setattr(service, "finish_run", partial(database.finish_run, db_path=db_path))
    monkeypatch.setattr(agent, "record_tool_event", partial(database.record_tool_event, db_path=db_path))
    monkeypatch.setattr(rag, "get_embedding", lambda text: [1.0])
    monkeypatch.setattr(tools, "get_rag_index", lambda: rag.build_index(rag.chunks))

    calls = [
        {
            "id": "search-call",
            "type": "function",
            "function": {
                "name": "search_fund_documents",
                "arguments": json.dumps({"fund_code": "F001", "query": "管理费", "version": "v1"}),
            },
        },
        {
            "id": "lookup-call",
            "type": "function",
            "function": {"name": "lookup_fund", "arguments": '{"fund_code": "F001"}'},
        },
    ]
    if not search_first:
        calls.reverse()
    tool_response = SimpleNamespace(
        tool_calls=[
            SimpleNamespace(id=call["id"], function=SimpleNamespace(**call["function"]))
            for call in calls
        ],
        model_dump=lambda **kwargs: {"role": "assistant", "tool_calls": calls},
    )
    answer = "F001 的 v1 管理费年费率为 0.80% [A0]。"
    model = AsyncMock(side_effect=[tool_response, SimpleNamespace(tool_calls=[], content=answer)])
    monkeypatch.setattr(agent, "call_model_with_tools_async", model)

    response = TestClient(api.app).post(route, json={"message": "查询 F001 的 v1 管理费和基金信息"})

    assert response.status_code == 200
    if route == "/ask/stream":
        event_names = [line for line in response.text.splitlines() if line.startswith("event: ")]
        assert event_names.count("event: tool_finished") == 2
        assert event_names[-1] == "event: run_completed"
    else:
        assert response.json()["answer"] == answer
    run = database.select_all_agent_runs(db_path)[0]
    assert run["status"] == "success"
    assert run["answer"] == answer
    events = database.get_tool_events(run["run_id"], db_path)
    assert [event["status"] for event in events] == ["success", "success"]
    search_event = next(event for event in events if event["tool_name"] == "search_fund_documents")
    search_result = json.loads(search_event["result"])
    assert [chunk["chunk_id"] for chunk in search_result["data"]] == ["A0"]
