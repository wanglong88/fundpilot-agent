import json
import httpx
from pathlib import Path
from datetime import datetime


BASE_URL = "http://127.0.0.1:8001"
BASE_DIR = Path(__file__).resolve().parent


def run_evaluation():

    cases = json.loads(
        (BASE_DIR / "dev_cases.json").read_text(
            encoding="utf-8"
        )
    )

    results = []

    result_dir = BASE_DIR / "results"
    result_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output_file = result_dir / f"baseline_{timestamp}.json"

    with httpx.Client(
        base_url=BASE_URL,
        timeout=240,
        trust_env=False
    ) as client:

        
        for case in cases:

            record = {
                **case,
                "status": "pending"
            }

            try:
                response = client.post(
                    "/ask",
                    json={"message": case["question"]}
                )

                record["http_status"] = response.status_code

                response.raise_for_status()

                data = response.json()

                run_id = data["run_id"]

                record["run_id"] = run_id
                record["actual_answer"] = data["answer"]

                trace_response = client.get(
                    f"/runs/{run_id}"
                )

                trace_response.raise_for_status()

                trace = trace_response.json()

                record["run"] = trace["run"]
                record["tool_events"] = trace["tool_events"]
                record["status"] = "collected"

            except Exception as e:
              record["status"] = "error"
              record["error"] = str(e)
              record["error_type"] = type(e).__name__

              print("异常类型：", type(e).__name__)
              print("异常详情：", str(e))

            results.append(record)

            print(case["id"], record["status"])

            output_file.write_text(
                json.dumps(
                    results,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

    print("评测结果已保存：", output_file)


if __name__ == "__main__":
    run_evaluation()