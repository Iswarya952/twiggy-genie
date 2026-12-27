
import asyncio
import json
import time
import re
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

import httpx

from backend.agent import run_agent

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset" / "intents.json"
REPORT = ROOT / "evals" / "results.json"
API_URL = "http://127.0.0.1:8000"

async def create_token(profile, client):
    data = {
        "diet": profile["diet"],
        "allergens": profile.get("allergens", []),
        "city": profile["city"],
        "budget": 2000
    }

    response = await client.post(
        f"{API_URL}/api/eval/token",
        json=data
    )
    response.raise_for_status()
    return response.json()["token"]


async def evaluate_intent(intent, client):
    token = await create_token(intent["profile"], client)

    output = StringIO()
    start = time.perf_counter()

    try:
        with redirect_stdout(output):
            await asyncio.sleep(4)
            answer = await run_agent(intent["text"], token)

        latency = round(time.perf_counter() - start, 2)
        trace = output.getvalue()
        tool_calls = len(re.findall(r"Calling MCP tool:", trace))

        return {
            "id": intent["id"],
            "request": intent["text"],
            "response": answer,
            "tool_calls": tool_calls,
            "latency_seconds": latency,
            "status": "COMPLETED"
        }

    except Exception as error:
        return {
            "id": intent["id"],
            "request": intent["text"],
            "response": repr(error) + "\n" + "".join(__import__("traceback").format_exception(error)), 
            "tool_calls": 0,
            "latency_seconds": round(time.perf_counter() - start, 2),
            "status": "ERROR"
        }


async def main():
    with open(DATASET, encoding="utf-8") as file:
        intents = json.load(file)

    selected = intents[10:25]
    results = []

    async with httpx.AsyncClient(timeout=30) as client:
        for index, intent in enumerate(selected, start=1):
            print(f"\nTesting {index}/25: {intent['text']}")

            result = await evaluate_intent(intent, client)
            results.append(result)

            print("Status:", result["status"])
            print("Tool calls:", result["tool_calls"])
            print("Latency:", result["latency_seconds"], "seconds")

    completed = sum(r["status"] == "COMPLETED" for r in results)
    total_calls = sum(r["tool_calls"] for r in results)
    total_latency = sum(r["latency_seconds"] for r in results)

    report = {
        "total_tested": len(results),
        "completed": completed,
        "errors": len(results) - completed,
        "average_tool_calls": round(total_calls / len(results), 2),
        "average_latency_seconds": round(total_latency / len(results), 2),
        "results": results
    }

    REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n========== EVALUATION SUMMARY ==========")
    print("Total tested:", len(results))
    print("Completed:", completed)
    print("Errors:", len(results) - completed)
    print("Average tool calls:", report["average_tool_calls"])
    print("Average latency:", report["average_latency_seconds"])
    print("Report saved:", REPORT)


if __name__ == "__main__":
    asyncio.run(main())
