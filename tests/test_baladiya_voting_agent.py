import asyncio

import pytest

import agent.baladiya_voting_agent as va


@pytest.fixture
def voting_state():

    return {
        "citizen_id": "DEMO-001",
        "municipality": "Kasserine",
        "proposal_id": "P001",
        "residency_verified": True
    }


@pytest.mark.parametrize(
    "residency, expected_status",
    [
        (True, "SIMULATED_VOTE_ACCEPTED"),
        (False, "RESIDENCY_REJECTED"),
        (None, "RESIDENCY_REJECTED")
    ]
)
def test_residency_voting(
    voting_state, monkeypatch,
    residency, expected_status
):

    if residency is None:
        voting_state.pop("residency_verified")
    else:
        voting_state["residency_verified"] = residency

    async def fake_mcp(tool_name, arguments):

        assert tool_name == "simulate_residency_vote"

        assert arguments["residency_verified"] is (
            residency is True
        )

        return {
            "eligible": arguments["residency_verified"],
            "simulation_only": True
        }

    monkeypatch.setattr(
        va, "call_mcp_tool", fake_mcp
    )

    agent = va.build_baladiya_voting_agent()

    result = asyncio.run(
        agent.ainvoke(voting_state)
    )

    assert result["status"] == expected_status

    assert result["context_trace"] == [
        "AGENTS.md",
        "zk-soulbound-residency-voter/SKILL.md"
    ]

    assert result["skills_trace"] == [
        "VotingIntake",
        "FastMCP::simulate_residency_vote"
    ]


def test_voting_mcp_error(
    voting_state, monkeypatch
):

    async def fake_mcp(tool_name, arguments):

        raise RuntimeError("MCP service unavailable")

    monkeypatch.setattr(
        va, "call_mcp_tool", fake_mcp
    )

    agent = va.build_baladiya_voting_agent()

    result = asyncio.run(
        agent.ainvoke(voting_state)
    )

    assert result["status"] == "REQUIRES_REVIEW"
    assert result["voting_result"] == {}


def test_invalid_voting_response(
    voting_state, monkeypatch
):

    async def fake_mcp(tool_name, arguments):

        return {
            "eligible": True,
            "simulation_only": False
        }

    monkeypatch.setattr(
        va, "call_mcp_tool", fake_mcp
    )

    agent = va.build_baladiya_voting_agent()

    result = asyncio.run(
        agent.ainvoke(voting_state)
    )

    assert result["status"] == "REQUIRES_REVIEW"
    assert result["voting_result"] == {}

# Baladiya-Trust - Technical responsibilities: Melek Ferjani, Jebari Mootassem
