# 初始化 SQLite 数据库，保存和查询 Agent 运行记录及工具调用事件。

import sqlite3
import json

from pathlib import Path
from contextlib import closing
from uuid import uuid4

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "fundpilot.db"
)

def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=DB_PATH):
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_runs (
                    run_id TEXT PRIMARY KEY,
                    user_input TEXT NOT NULL,
                    answer TEXT,
                    status TEXT NOT NULL,
                    duration_ms INTEGER,
                    error_type TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                            CREATE TABLE IF NOT EXISTS tool_events (
                                id INTEGER PRIMARY KEY,
                                run_id TEXT NOT NULL,
                                round_no INTEGER,
                                tool_call_id TEXT NOT NULL,
                                tool_name TEXT,
                                arguments TEXT,
                                result TEXT,
                                status TEXT NOT NULL,
                                FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
                            )
                        """)


def select_all_agent_runs(db_path=DB_PATH):
    with closing(get_connection(db_path)) as conn:
        with conn:
            cursor = conn.execute("SELECT * FROM agent_runs")
            return [dict(row) for row in cursor.fetchall()]


def delete_agent_run(run_id: str, db_path=DB_PATH):
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute("DELETE FROM agent_runs WHERE run_id = ?", (run_id,))



# 创建运行记录，初始状态为 running
def create_run(
    run_id: str,
    user_input: str,
    db_path=DB_PATH
):
    # TODO: INSERT INTO agent_runs
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute(
                "INSERT INTO agent_runs (run_id, user_input, status, duration_ms, error_type) VALUES (?, ?, ?, ?, ?)",
                (run_id, user_input, "running", 0, None),
            )

# 更新执行状态、回答、耗时及异常类型
def finish_run(
    run_id: str,
    status: str,
    answer: str | None,
    duration_ms: int,
    error_type: str | None = None,
    db_path=DB_PATH
):
    # TODO: UPDATE
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute(
                "UPDATE agent_runs SET status = ?, answer = ?, duration_ms = ?, error_type = ? WHERE run_id = ?",
                (status, answer, duration_ms, error_type, run_id),
            )

# 根据 run_id 查询运行记录
def get_run(
    run_id: str,
    db_path=DB_PATH
):
    with closing(get_connection(db_path)) as conn:
        cursor = conn.execute(
            "SELECT * FROM agent_runs WHERE run_id = ?",
            (run_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row is not None else None

# 记录工具调用事件
def record_tool_event(
    run_id: str,
    round_no: int,
    tool_call_id: str,
    tool_name: str,
    arguments: str,
    result: str,
    status: str,
    db_path=DB_PATH
):
    # TODO: INSERT INTO tool_events
    with closing(get_connection(db_path)) as conn:
        with conn:
            conn.execute(
                "INSERT INTO tool_events (run_id, round_no, tool_call_id, tool_name, arguments, result, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, round_no, tool_call_id, tool_name, arguments, result, status),
            )

# 查询所有工具调用事件
def select_all_tool_events(db_path=DB_PATH):
    with closing(get_connection(db_path)) as conn:
        cursor = conn.execute("SELECT * FROM tool_events")
        return [dict(row) for row in cursor.fetchall()]


# 查询工具调用事件
def get_tool_events(
    run_id: str,
    db_path=DB_PATH
):
    with closing(get_connection(db_path)) as conn:
        cursor = conn.execute(    
                """
                SELECT * FROM tool_events
                WHERE run_id = ?
                ORDER BY round_no ASC, id ASC
                """,
                (run_id,),
            )
        return [dict(row) for row in cursor.fetchall()]

if __name__ == "__main__":
    init_db()
    # print(insert_agent_run(
    #     run_id="12345",
    #     user_input="查询基金代码",
    #     answer="123456",
    #     status="success",
    #     duration_ms=1000,
    # ))
    # print(select_all_agent_runs())
    # print(select_tool_events("12345"))
    # create_run(str(uuid4()), "查询基金代码")
    # delete_agent_run("12345")
    # finish_run("5f54c2a3-0e88-49ee-a178-8d6ff252c6e7", "success", "回答", 1000)
    # print(get_run("5f54c2a3-0e88-49ee-a178-8d6ff252c6e7"))
    # record_tool_event(
    #     run_id="5f54c2a3-0e88-49ee-a178-8d6ff252c6e7",
    #     round_no=1,
    #     tool_call_id="query_fund",
    #     tool_name="query_fund",
    #     arguments="{'fund_code': '123456'}",
    #     result="{'fund_code': '123456', 'fund_name': '基金名称'}",
    #     status="success",
    # )
    # print(get_tool_events("5f54c2a3-0e88-49ee-a178-8d6ff252c6e7"))
    # print(select_all_agent_runs())
    print(select_all_tool_events())
