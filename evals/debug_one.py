
import asyncio
import json
import traceback
import httpx

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from backend.agent import run_agent

ROOT = Path(__file__).resolve().parent.parent


async def main():
    with open(ROOT / "dataset" / "intents.json", encoding="utf-8") as f:
        intents = json.load(f)

    intent = intents[5]

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://127.0.0.1:8000/api/eval/token",
            json={
                "diet": intent["profile"]["diet"],
                "allergens": intent["profile"]["allergens"],
                "city": intent["profile"]["city"],
                "budget": 2000
            }
        )

        response.raise_for_status()
        token = response.json()["token"]

    output = StringIO()

    try:
        with redirect_stdout(output):
            answer = await run_agent(intent["text"], token)

        print("ANSWER:", answer)
        print("\nTOOL TRACE:")
        print(output.getvalue())

    except BaseException as error:
        print("\nFULL ERROR TRACEBACK:")
        traceback.print_exception(
            type(error),
            error,
            error.__traceback__,
            chain=True
        )


if __name__ == "__main__":
    asyncio.run(main())
