
import asyncio
import sys
import json
import pytest

from unittest.mock import patch
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import AnyUrl

from mcp_server.baladiya_mcp import (
    get_municipal_budget,
    get_public_works_unit_costs,
    estimate_project_cost,
    calculate_quadratic_funding,
    analyze_citizen_proposal,
    compare_citizen_proposals
)


# ==========================
# UNIT TESTS
# ==========================

def test_municipal_budget():
    result = get_municipal_budget("kasserine")

    assert result["municipality"] == "Kasserine"
    assert result["available_budget"] == 50000
    assert result["currency"] == "TND"
    assert result["data_source"] == "SIMULATED"
    assert result["requires_human_approval"] is True


def test_unknown_municipality():
    with pytest.raises(ValueError):
        get_municipal_budget("Unknown")


def test_public_works_unit_costs():
    result = get_public_works_unit_costs()
    costs = result["unit_costs"]

    assert len(costs) == 4
    assert costs["ROADS"]["unit_price"] == 45
    assert costs["LIGHTING"]["unit_price"] == 850
    assert costs["WASTE"]["unit_price"] == 250
    assert costs["EDUCATION"]["unit_price"] == 120
    assert result["data_source"] == "SIMULATED"


def test_project_cost_estimation():
    result = estimate_project_cost("ROADS", 100)

    assert result["estimated_cost"] == 4500
    assert result["requires_human_review"] is True


def test_quadratic_funding():
    projects = {
        "P001": [10, 20, 30],
        "P002": [50, 50]
    }

    result = calculate_quadratic_funding(
        projects, "Kasserine"
    )

    assert result["projects_count"] == 2

    assert result["total_allocated_matching"] == (
        pytest.approx(211.92)
    )

    assert result["remaining_budget"] == (
        pytest.approx(49788.08)
    )

    assert result["requires_human_approval"] is True


def test_citizen_proposal_analysis():
    with patch(
        "mcp_server.baladiya_mcp."
        "DarjaProposalClustererSkill.execute_semantic"
    ) as mocked_skill:

        mocked_skill.return_value = {
            "category": "ROADS",
            "analysis_method": "GROQ_LLM",
            "fallback_used": False
        }

        result = analyze_citizen_proposal(
            "Fama barcha 7ofrat", "Kasserine"
        )

        assert result["category"] == "ROADS"

        mocked_skill.assert_called_once_with(
            "Fama barcha 7ofrat", "Kasserine"
        )


def test_duplicate_proposals():
    proposal_a = {"id": "P001"}
    proposal_b = {"id": "P002"}

    with patch(
        "mcp_server.baladiya_mcp."
        "ProposalDeduplicator.compare"
    ) as mocked_skill:

        mocked_skill.return_value = {
            "is_potential_duplicate": True,
            "requires_human_review": True
        }

        result = compare_citizen_proposals(
            proposal_a, proposal_b
        )

        assert result["is_potential_duplicate"] is True
        assert result["requires_human_review"] is True

        mocked_skill.assert_called_once_with(
            proposal_a, proposal_b
        )


# ==========================
# MCP INTEGRATION TEST
# ==========================

async def check_mcp_protocol():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.baladiya_mcp"]
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:

            await session.initialize()
            print("\nMCP connection established")

            # Discover MCP tools

            tools = await session.list_tools()
            tool_names = {tool.name for tool in tools.tools}

            
            assert tool_names == {
                "get_municipal_budget",
                "analyze_citizen_proposal",
                "calculate_quadratic_funding",
                "estimate_project_cost",
                "compare_citizen_proposals",
                "detect_project_anomaly",
                "simulate_residency_vote"
            }


            print("\n5 MCP tools discovered")

            # Call a remote MCP tool

            result = await session.call_tool(
                "get_municipal_budget",
                arguments={"municipality": "Kasserine"}
            )

            assert not result.isError

            budget = json.loads(result.content[0].text)

            assert budget["available_budget"] == 50000

            print("\nMunicipal budget tool OK")

            # Read the first MCP resource

            resource = await session.read_resource(
                AnyUrl(
                    "baladiya://municipality/Kasserine/budget-policy"
                )
            )

            policy = json.loads(resource.contents[0].text)

            assert policy["currency"] == "TND"

            print("\nBudget policy resource OK")

            # Read the second MCP resource

            resource = await session.read_resource(
                AnyUrl(
                    "baladiya://public-works/unit-costs"
                )
            )

            costs = json.loads(resource.contents[0].text)

            assert costs["unit_costs"]["ROADS"]["unit_price"] == 45

            print("\nPublic works unit costs resource OK")

            # Call the cost estimation tool

            result = await session.call_tool(
                "estimate_project_cost",
                arguments={
                    "category": "ROADS",
                    "quantity": 100
                }
            )

            assert not result.isError

            estimation = json.loads(result.content[0].text)

            assert estimation["estimated_cost"] == 4500

            print("\nCost estimation tool OK")

            # Retrieve MCP prompt

            prompt = await session.get_prompt(
                "municipal_auditor_prompt",
                arguments={"municipality": "Kasserine"}
            )

            assert len(prompt.messages) > 0

            print("\nMCP prompt received successfully")


def test_real_mcp_connection():
    asyncio.run(check_mcp_protocol())

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
