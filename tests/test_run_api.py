from functools import partial

from fastapi.testclient import TestClient

from app import api, database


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
