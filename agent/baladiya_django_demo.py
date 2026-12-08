
import asyncio
import os
from uuid import uuid4
from pprint import pprint

from langgraph.types import Command
from agent.django_api_client import DjangoAPIClient
from agent.baladiya_agent import build_baladiya_agent


async def main():

    if os.getenv("BALADIYA_DATA_MODE") != "DJANGO":
        raise RuntimeError("Django mode must be enabled.")

    client = DjangoAPIClient()

    proposal_id = int(os.environ["DEMO_PROPOSAL_ID"])
    proposal = client.get_proposal(proposal_id)

    municipalities = client.get_municipalities()

    municipality = next(
        item["name"]
        for item in municipalities
        if item["id"] == proposal["municipality"]
    )

    contributions = client.get_contributions(proposal_id)

    existing_proposals = [
        item
        for item in client.get_existing_proposals(municipality)
        if item["id"] != str(proposal_id)
    ]

    thread_id = f"django-{uuid4().hex}"

    state = {
        "thread_id": thread_id,
        "municipality": municipality,
        "darja_input": proposal["description"],
        "quantity": proposal["quantity"],
        "location": proposal["location"],
        "project_id": str(proposal_id),
        "contributions": contributions,
        "existing_proposals": existing_proposals,
        "correction_attempts": 0,
    }

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    print("\n===== PROPOSAL LOADED FROM DJANGO =====")
    pprint(state)

    graph = build_baladiya_agent()

    await graph.ainvoke(state, config=config)

    snapshot = await graph.aget_state(config)
    result = snapshot.values

    print("\n===== LANGGRAPH RESULT =====")
    pprint(result)

    if not snapshot.interrupts:
        print("Workflow stopped before human approval.")
        print("Status:", result.get("status"))
        return

    if result.get("policy_report", {}).get("compliant") is not True:
        raise RuntimeError("Policy validation failed.")

    if result.get("funding_result", {}).get("data_source") != "DJANGO_REST_API":
        raise RuntimeError("Unexpected funding data source.")

    saved = client.save_workflow_result(
        thread_id=thread_id,
        proposal_id=proposal_id,
        parsed_proposal=result.get("parsed_proposal"),
        funding_result=result.get("funding_result"),
        anomaly_report=result.get("anomaly_report"),
        policy_report=result.get("policy_report"),
    )

    print("\n===== RESULT SAVED IN DJANGO =====")
    print("Thread ID:", thread_id)
    print("Result ID:", saved["id"])
    print("Human decision:", saved["human_decision"])

    print("\n===== WAITING FOR AUTHENTICATED AUDITOR =====")

    while True:

        input("\nPress Enter after the auditor has decided...")

        decision = client.get_human_decision(thread_id)

        if decision["human_decision"] == "PENDING":
            print("Decision still pending.")
            continue

        if decision["human_decision"] not in (
            "APPROVED", "REJECTED"
        ):
            raise RuntimeError("Invalid human decision.")

        if not decision["decided_by"]:
            raise RuntimeError("Authenticated reviewer missing.")

        print("\n===== AUTHENTICATED HUMAN DECISION =====")
        pprint(decision)

        final_result = await graph.ainvoke(
            Command(
                resume={
                    "approved": (
                        decision["human_decision"] == "APPROVED"
                    )
                }
            ),
            config=config,
        )

        print("\n===== FINAL WORKFLOW RESULT =====")
        pprint(final_result)

        print("\nFinal status:", final_result.get("status"))
        print("Django LangGraph integration: SUCCESS")

        break


if __name__ == "__main__":
    asyncio.run(main())

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Melek Ferjani
