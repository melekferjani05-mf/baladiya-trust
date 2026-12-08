
import asyncio
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from agent.baladiya_agent import call_mcp_tool
from agent.skill_context_loader import SkillContextLoader


class BaladiyaVotingState(TypedDict, total=False):

    citizen_id: str
    municipality: str
    proposal_id: str
    residency_verified: bool

    context_trace: list[str]
    skills_trace: list[str]

    voting_result: dict
    status: str
    final_explanation: str


async def voting_intake_node(
    state: BaladiyaVotingState
) -> dict:

    loader = SkillContextLoader()

    loader.load_global_context()

    loader.discover_skills()

    return {
        "context_trace": ["AGENTS.md"],
        "skills_trace": ["VotingIntake"],
        "status": "VOTE_RECEIVED"
    }


async def residency_voting_node(
    state: BaladiyaVotingState
) -> dict:

    loader = SkillContextLoader()

    loader.activate_skill(
        "zk-soulbound-residency-voter"
    )

    context_trace = state["context_trace"] + [
        "zk-soulbound-residency-voter/SKILL.md"
    ]

    trace = state["skills_trace"] + [
        "FastMCP::simulate_residency_vote"
    ]

    try:

        result = await asyncio.wait_for(
            call_mcp_tool(
                "simulate_residency_vote",
                {
                    "citizen_id": state["citizen_id"],
                    "municipality": state["municipality"],
                    "proposal_id": state["proposal_id"],
                    "residency_verified": state.get(
                        "residency_verified", False
                    ) is True
                }
            ),
            timeout=30
        )

        if result.get("simulation_only") is not True:
            raise ValueError("Unexpected execution mode")

        if type(result.get("eligible")) is not bool:
            raise ValueError("Invalid eligibility result")

    except Exception:

        return {
            "context_trace": context_trace,
            "skills_trace": trace,
            "voting_result": {},
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Residency voting verification failed."
            )
        }

    if result["eligible"]:

        status = "SIMULATED_VOTE_ACCEPTED"

        explanation = (
            "Simulated vote accepted. "
            "No blockchain transaction was executed."
        )

    else:

        status = "RESIDENCY_REJECTED"

        explanation = (
            "Vote rejected because residency "
            "was not verified."
        )

    return {
        "voting_result": result,
        "context_trace": context_trace,
        "skills_trace": trace,
        "status": status,
        "final_explanation": explanation
    }


def build_baladiya_voting_agent():

    graph = StateGraph(BaladiyaVotingState)

    graph.add_node(
        "voting_intake", voting_intake_node
    )

    graph.add_node(
        "residency_voting", residency_voting_node
    )

    graph.add_edge(START, "voting_intake")

    graph.add_edge(
        "voting_intake", "residency_voting"
    )

    graph.add_edge("residency_voting", END)

    return graph.compile()

# Baladiya-Trust - Technical responsibilities: Melek Ferjani, Jebari Mootassem
