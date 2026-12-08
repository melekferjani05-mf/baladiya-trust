
import argparse
import asyncio
import sys

from pprint import pprint

from langgraph.types import Command
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from agent.baladiya_agent import build_baladiya_agent
from agent.baladiya_persistence import get_database_connection


async def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "action",
        choices=["start", "resume"]
    )

    parser.add_argument("thread_id")

    args = parser.parse_args()

    connection_string = get_database_connection()

    config = {
        "configurable": {
            "thread_id": args.thread_id
        }
    }

    async with AsyncPostgresSaver.from_conn_string(
        connection_string
    ) as checkpointer:

        agent = build_baladiya_agent(
            checkpointer=checkpointer
        )

        snapshot = await agent.aget_state(config)

        if args.action == "start":

            if snapshot.values:
                print("Thread already exists.")
                print("Use resume or a new thread ID.")
                return

            initial_state = {
                "thread_id": args.thread_id,
                "municipality": "Kasserine",
                "darja_input": (
                    "Fama barcha 7ofrat fel kayes fi houmti"
                ),
                "quantity": 100,
                "project_id": "P001",
                "contributions": [1000, 1000, 1000],
                "location": "Rue Habib Bourguiba",
                "existing_proposals": [
                    {
                        "id": "P002",
                        "municipality": "Kasserine",
                        "category": "LIGHTING",
                        "location": "Rue Habib Bourguiba",
                        "original_text": (
                            "Dhaw fel kayes ma yekhdemch"
                        )
                    }
                ],
                "correction_attempts": 0
            }

            result = await agent.ainvoke(
                initial_state,
                config=config
            )

            if result.get("__interrupt__"):

                print("\n===== WORKFLOW PAUSED =====\n")

                for pending in result["__interrupt__"]:
                    pprint(pending.value)

                print("\nCheckpoint saved in PostgreSQL")
                print("Thread ID:", args.thread_id)
                print("Program can now be closed.")

            else:
                print("Status:", result["status"])
                print(result["final_explanation"])

        else:

            if not snapshot.interrupts:
                print("No pending approval for this thread.")
                return

            print("\n===== CHECKPOINT RESTORED =====\n")

            print("Thread ID:", args.thread_id)

            print(
                "Restored correction attempts:",
                snapshot.values.get("correction_attempts")
            )

            for pending in snapshot.interrupts:
                pprint(pending.value)

            answer = ""

            while answer not in ("yes", "no"):
                answer = input(
                    "Approve simulated funding? (yes/no): "
                ).strip().lower()

            result = await agent.ainvoke(
                Command(
                    resume={
                        "approved": answer == "yes"
                    }
                ),
                config=config
            )

            print("\n===== FINAL RESULT =====\n")

            print("Status:", result["status"])

            pprint(result["human_decision"])
            pprint(result["skills_trace"])

            print(result["final_explanation"])


if __name__ == "__main__":

    if sys.platform == "win32":
        asyncio.run(
            main(),
            loop_factory=asyncio.SelectorEventLoop
        )
    else:
        asyncio.run(main())

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
