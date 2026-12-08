
import argparse
import asyncio
import os
import sys

from pprint import pprint

from langgraph.types import Command
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from agent.baladiya_agent import build_baladiya_agent
from agent.baladiya_persistence import get_database_connection
from agent.django_api_client import DjangoAPIClient


def load_proposal_state(client, proposal_id, thread_id):

    proposal = client.get_proposal(proposal_id)

    municipality = next(
        item["name"]
        for item in client.get_municipalities()
        if item["id"] == proposal["municipality"]
    )

    existing_proposals = [
        item
        for item in client.get_existing_proposals(municipality)
        if item["id"] != str(proposal_id)
    ]

    return {
        "thread_id": thread_id,
        "municipality": municipality,
        "darja_input": proposal["description"],
        "quantity": proposal["quantity"],
        "location": proposal["location"],
        "project_id": str(proposal_id),
        "contributions": client.get_contributions(proposal_id),
        "existing_proposals": existing_proposals,
        "correction_attempts": 0,
    }


def publish_result(client, state):

    thread_id = state["thread_id"]
    proposal_id = int(state["project_id"])

    if state.get("policy_report", {}).get("compliant") is not True:
        raise RuntimeError("Policy validation failed.")

    if state.get("funding_result", {}).get(
        "data_source"
    ) != "DJANGO_REST_API":
        raise RuntimeError("Unexpected funding source.")

    existing = client._list(
        "agent-results",
        thread_id=thread_id,
    )

    if len(existing) > 1:
        raise RuntimeError("Duplicate workflow results.")

    if existing:

        saved = existing[0]

        if saved["proposal"] != proposal_id:
            raise RuntimeError("Proposal mismatch.")

        if saved["funding_result"] != state["funding_result"]:
            raise RuntimeError("Funding result mismatch.")

        return saved

    return client.save_workflow_result(
        thread_id=thread_id,
        proposal_id=proposal_id,
        parsed_proposal=state.get("parsed_proposal"),
        funding_result=state.get("funding_result"),
        anomaly_report=state.get("anomaly_report"),
        policy_report=state.get("policy_report"),
    )


async def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "action",
        choices=["start", "resume", "recover"]
    )

    parser.add_argument("thread_id")

    parser.add_argument(
        "--proposal-id",
        type=int
    )

    args = parser.parse_args()

    if not args.thread_id.strip() or len(args.thread_id) > 64:
        parser.error("Thread ID must contain 1 to 64 characters.")

    if args.action == "start" and not args.proposal_id:
        parser.error("--proposal-id is required for start.")

    if os.getenv("BALADIYA_DATA_MODE") != "DJANGO":
        raise RuntimeError("Enable Django mode first.")

    client = DjangoAPIClient()
    connection_string = get_database_connection()

    config = {
        "configurable": {
            "thread_id": args.thread_id
        }
    }

    async with AsyncPostgresSaver.from_conn_string(
        connection_string
    ) as checkpointer:

        await checkpointer.setup()

        graph = build_baladiya_agent(
            checkpointer=checkpointer,
            enable_settlement=(
                os.getenv("BALADIYA_ENABLE_SETTLEMENT") == "1"
            )
        )

        snapshot = await graph.aget_state(config)

        if args.action == "recover":

            if not snapshot.values:
                raise RuntimeError("Checkpoint not found.")

            if snapshot.values.get("status") != "POLICY_COMPLIANT":
                raise RuntimeError("Workflow not policy compliant.")

            if not snapshot.interrupts:
                raise RuntimeError("No pending human approval.")

            saved = publish_result(client, snapshot.values)

            print("===== WORKFLOW PAUSED =====")
            print("Result ID:", saved["id"])
            print("Human decision:", saved["human_decision"])
            print("SUCCESS: Existing checkpoint recovered")
            return

        if args.action == "start":

            if snapshot.values:
                print("Thread already exists.")
                print("Use resume or a new thread ID.")
                return

            if client._list(
                "agent-results",
                thread_id=args.thread_id
            ):
                raise RuntimeError("Thread already exists in Django.")

            state = load_proposal_state(
                client,
                args.proposal_id,
                args.thread_id
            )

            print("\n===== DJANGO PROPOSAL LOADED =====")
            pprint(state)

            await graph.ainvoke(
                state,
                config=config
            )

            snapshot = await graph.aget_state(config)

            if not snapshot.interrupts:

                print("Workflow stopped before approval.")
                print("Status:", snapshot.values.get("status"))

                pprint(
                    snapshot.values.get("final_explanation")
                )

                return

            saved = publish_result(
                client,
                snapshot.values
            )

            print("\n===== WORKFLOW PAUSED =====")

            for pending in snapshot.interrupts:
                pprint(pending.value)

            print("\nCheckpoint saved in PostgreSQL")
            print("Workflow result saved in Django")
            print("Thread ID:", args.thread_id)
            print("Result ID:", saved["id"])
            print("Human decision:", saved["human_decision"])
            print("Program can now be closed.")

        else:

            if not snapshot.interrupts:
                if snapshot.values.get("status") == "BLOCKCHAIN_ANCHORED":
                    receipt = snapshot.values["zk_receipt"]

                    saved = publish_result(client, snapshot.values)

                    persisted = client.save_settlement_receipt(
                        result_id=saved["id"],
                        tx_hash=receipt["tx_hash"]
                    )

                    print("SUCCESS: Existing blockchain receipt recovered")
                    print("Result ID:", persisted["id"])
                    print("TX Hash:", persisted["tx_hash"])
                    print("Verified:", persisted["zk_receipt"]["verified"])
                    print("No new blockchain transaction executed.")
                    return

                print("No pending approval for this thread.")
                print("Status:", snapshot.values.get("status"))
                return

            print("\n===== POSTGRESQL CHECKPOINT RESTORED =====")

            print("Thread ID:", args.thread_id)

            print(
                "Restored correction attempts:",
                snapshot.values.get("correction_attempts")
            )

            saved = publish_result(
                client,
                snapshot.values
            )

            decision = saved["human_decision"]

            if decision == "PENDING":
                print("Auditor decision still pending.")
                return

            if decision not in ("APPROVED", "REJECTED"):
                raise RuntimeError("Invalid human decision.")

            if not saved.get("decided_by") or not saved.get("decided_at"):
                raise RuntimeError("Authenticated reviewer missing.")

            print("\n===== AUTHENTICATED DJANGO DECISION =====")

            pprint({
                "human_decision": decision,
                "decided_by": saved["decided_by"],
                "decided_at": saved["decided_at"],
            })

            result = await graph.ainvoke(
                Command(
                    resume={
                        "approved": decision == "APPROVED",
                        **({
                            "reviewer_id": saved["decided_by"],
                            "reviewed_at": saved["decided_at"]
                        } if os.getenv(
                            "BALADIYA_ENABLE_SETTLEMENT"
                        ) == "1" else {})
                    }
                ),
                config=config
            )

            if result["status"] == "BLOCKCHAIN_ANCHORED":
                receipt = result["zk_receipt"]

                saved_receipt = client.save_settlement_receipt(
                    result_id=saved["id"],
                    tx_hash=receipt["tx_hash"]
                )

                print("\n===== DJANGO SETTLEMENT SAVED =====")
                print("Result ID:", saved_receipt["id"])
                print("TX Hash:", saved_receipt["tx_hash"])
                print(
                    "Verified:",
                    saved_receipt["zk_receipt"]["verified"]
                )

            print("\n===== FINAL RESULT =====")

            print("Status:", result["status"])

            pprint(result["human_decision"])

            if os.getenv("BALADIYA_ENABLE_SETTLEMENT") == "1":
                print("\n===== BLOCKCHAIN RECEIPT =====")
                pprint(result.get("zk_receipt", {}))

                if (
                    decision == "APPROVED"
                    and result["status"] != "BLOCKCHAIN_ANCHORED"
                ):
                    print("Blockchain settlement not verified.")
                    print(result["final_explanation"])
                    raise SystemExit(1)

            pprint(result["skills_trace"])

            print(result["final_explanation"])

            print(
                "\nDjango PostgreSQL LangGraph integration: SUCCESS"
            )


if __name__ == "__main__":

    if sys.platform == "win32":
        asyncio.run(
            main(),
            loop_factory=asyncio.SelectorEventLoop
        )
    else:
        asyncio.run(main())

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali
