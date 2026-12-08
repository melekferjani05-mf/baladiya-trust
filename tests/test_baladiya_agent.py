import os
import sys

from uuid import uuid4
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from agent.baladiya_persistence import get_database_connection

import asyncio
import pytest

from unittest.mock import AsyncMock
from langgraph.types import Command

from agent import baladiya_agent as ba

from mcp_server.baladiya_mcp import (
    get_municipal_budget,
    estimate_project_cost,
    calculate_quadratic_funding
)


# ==========================
# TEST FIXTURES
# ==========================

@pytest.fixture
def initial_state():

    return {
        "thread_id": "test-baladiya-001",
        "municipality": "Kasserine",
        "darja_input": (
            "Fama barcha 7ofrat fel kayes fi houmti"
        ),
        "quantity": 100,
        "project_id": "P001",
        "contributions": [10, 20, 30],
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


@pytest.fixture
def config():

    return {
        "configurable": {
            "thread_id": "test-baladiya-001"
        }
    }


@pytest.fixture
def mock_mcp(monkeypatch):

    async def fake_mcp(tool_name, arguments):

        if tool_name == "analyze_citizen_proposal":

            return {
                "category": "ROADS",
                "municipality": arguments["municipality"],
                "analysis_method": "GROQ_LLM",
                "fallback_used": False,
                "summary_fr": "Reparation des routes",
                "intent": "repair"
            }

        if tool_name == "compare_citizen_proposals":

            duplicate = (
                arguments["proposal_a"]["category"]
                == arguments["proposal_b"]["category"]
            )

            return {
                "is_potential_duplicate": duplicate,
                "requires_human_review": duplicate,
                "analysis_method": "TEST_MOCK"
            }

        if tool_name == "get_municipal_budget":

            return get_municipal_budget(
                arguments["municipality"]
            )

        if tool_name == "estimate_project_cost":

            return estimate_project_cost(
                arguments["category"],
                arguments["quantity"]
            )

        if tool_name == "calculate_quadratic_funding":

            return calculate_quadratic_funding(
                arguments["projects"],
                arguments["municipality"]
            )

        raise ValueError("Unknown MCP tool")

    mock = AsyncMock(side_effect=fake_mcp)

    monkeypatch.setattr(
        ba,
        "call_mcp_tool",
        mock
    )

    return mock


# ==========================
# TEST 1: NORMAL WORKFLOW
# ==========================

def test_normal_workflow(
    initial_state, config, mock_mcp
):

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["parsed_proposal"]["category"] == "ROADS"

    assert result["cost_estimation"]["estimated_cost"] == 4500

    assert result["policy_report"]["compliant"] is True

    assert result["correction_attempts"] == 0

    assert result["status"] == "POLICY_COMPLIANT"


# ==========================
# TEST 2: SELF-CORRECTION
# ==========================

def test_self_correction(
    initial_state, config, mock_mcp
):

    initial_state["contributions"] = [
        1000, 1000, 1000
    ]

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    project = result["funding_result"]["projects"]["P001"]

    assert result["correction_attempts"] == 1

    assert project["approved_matching"] == 1500

    assert project["total_funding"] == 4500

    assert result["policy_report"]["compliant"] is True

    assert result["skills_trace"].count("PolicyGate") == 2

    assert "SelfCorrection" in result["skills_trace"]


# ==========================
# TEST 3: ORIGINAL RESULT
# ==========================

def test_original_funding_preserved(
    initial_state, config, mock_mcp
):

    initial_state["contributions"] = [
        1000, 1000, 1000
    ]

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    original = result[
        "original_funding_result"
    ]["projects"]["P001"]

    corrected = result[
        "funding_result"
    ]["projects"]["P001"]

    assert original["approved_matching"] == 6000

    assert corrected["approved_matching"] == 1500

    assert original["total_funding"] == 9000

    assert corrected["total_funding"] == 4500


# ==========================
# TEST 4: DUPLICATE DETECTION
# ==========================

def test_duplicate_blocks_funding(
    initial_state, config, mock_mcp
):

    initial_state["existing_proposals"][0][
        "category"
    ] = "ROADS"

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["status"] == "REQUIRES_REVIEW"

    assert result["deduplication_report"][
        "potential_duplicates"
    ] == ["P002"]

    assert not result.get("funding_result")

    assert (
        "FastMCP::calculate_quadratic_funding"
        not in result["skills_trace"]
    )


# ==========================
# TEST 5: MISSING LOCATION
# ==========================

def test_missing_location(
    initial_state, config, mock_mcp
):

    initial_state.pop("location")

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["status"] == "REQUIRES_REVIEW"

    assert result["deduplication_report"][
        "status"
    ] == "NOT_CHECKED"

    assert not result.get("funding_result")


# ==========================
# TEST 6: MISSING QUANTITY
# ==========================

def test_missing_quantity(
    initial_state, config, mock_mcp
):

    initial_state.pop("quantity")

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["status"] == "REQUIRES_REVIEW"

    assert not result.get("cost_estimation")

    assert not result.get("funding_result")


# ==========================
# TEST 7: NON-CORRECTABLE
# FINANCIAL VIOLATION
# ==========================

def test_contributions_exceed_cost(
    initial_state, config, mock_mcp
):

    initial_state["contributions"] = [
        2000, 2000, 2000
    ]

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["status"] == "REQUIRES_REVIEW"

    assert result["policy_report"]["compliant"] is False

    assert result["policy_report"]["correctable"] is False

    assert (
        "CONTRIBUTIONS_EXCEED_COST"
        in result["policy_report"]["violations"]
    )

    assert not result.get("__interrupt__")


# ==========================
# TEST 8: CORRECTION LIMIT
# ==========================

def test_correction_attempt_limit(
    initial_state, config, mock_mcp
):

    initial_state["contributions"] = [
        1000, 1000, 1000
    ]

    initial_state["correction_attempts"] = (
        ba.MAX_CORRECTION_ATTEMPTS
    )

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["status"] == "REQUIRES_REVIEW"

    assert result["policy_report"]["compliant"] is False

    assert (
        "SelfCorrection"
        not in result["skills_trace"]
    )

    assert not result.get("__interrupt__")


# ==========================
# TEST 9: HUMAN APPROVAL
# ==========================

def test_human_approval(
    initial_state, config, mock_mcp
):

    async def scenario():

        agent = ba.build_baladiya_agent()

        paused = await agent.ainvoke(
            initial_state,
            config=config
        )

        assert paused.get("__interrupt__")

        calls_before_resume = mock_mcp.call_count

        result = await agent.ainvoke(
            Command(resume={"approved": True}),
            config=config
        )

        assert result["status"] == "HUMAN_APPROVED"

        assert result["human_decision"]["approved"] is True

        assert result["human_decision"][
            "funds_released"
        ] is False

        assert result["human_decision"][
            "simulation_only"
        ] is True

        assert mock_mcp.call_count == calls_before_resume

    asyncio.run(scenario())


# ==========================
# TEST 10: HUMAN REJECTION
# ==========================

def test_human_rejection(
    initial_state, config, mock_mcp
):

    async def scenario():

        agent = ba.build_baladiya_agent()

        paused = await agent.ainvoke(
            initial_state,
            config=config
        )

        assert paused.get("__interrupt__")

        result = await agent.ainvoke(
            Command(resume={"approved": False}),
            config=config
        )

        assert result["status"] == "HUMAN_REJECTED"

        assert result["human_decision"]["approved"] is False

        assert result["human_decision"][
            "funds_released"
        ] is False

    asyncio.run(scenario())


# ==========================
# TEST 11: POSTGRESQL PERSISTENCE
# ==========================

@pytest.mark.skipif(
    os.getenv("BALADIYA_TEST_POSTGRES") != "1",
    reason="PostgreSQL integration test is opt-in"
)
def test_postgresql_persistence(
    initial_state, mock_mcp
):

    connection_string = get_database_connection()

    thread_id = f"test-pg-{uuid4()}"

    initial_state["thread_id"] = thread_id
    initial_state["contributions"] = [
        1000, 1000, 1000
    ]

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    async def scenario():

        # First database connection

        async with AsyncPostgresSaver.from_conn_string(
            connection_string
        ) as checkpointer:

            agent = ba.build_baladiya_agent(
                checkpointer=checkpointer
            )

            paused = await agent.ainvoke(
                initial_state,
                config=config
            )

            assert paused.get("__interrupt__")

            assert paused["correction_attempts"] == 1

        # First connection closed

        calls_before_resume = mock_mcp.call_count

        # New connection and new graph instance

        async with AsyncPostgresSaver.from_conn_string(
            connection_string
        ) as checkpointer:

            restored_agent = ba.build_baladiya_agent(
                checkpointer=checkpointer
            )

            snapshot = await restored_agent.aget_state(
                config
            )

            assert snapshot.interrupts

            assert snapshot.values[
                "correction_attempts"
            ] == 1

            result = await restored_agent.ainvoke(
                Command(resume={"approved": True}),
                config=config
            )

            assert result["status"] == "HUMAN_APPROVED"

            assert result["human_decision"][
                "approved"
            ] is True

            assert result["human_decision"][
                "funds_released"
            ] is False

            assert result["funding_result"][
                "total_allocated_matching"
            ] == 1500

            assert mock_mcp.call_count == calls_before_resume

    if sys.platform == "win32":
        asyncio.run(
            scenario(),
            loop_factory=asyncio.SelectorEventLoop
        )
    else:
        asyncio.run(scenario())


def test_context_loading_normal_workflow(
    initial_state, config, mock_mcp
):

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["context_trace"] == [
        "AGENTS.md",
        "darja-proposal-clusterer/SKILL.md",
        "quadratic-funding/SKILL.md"
    ]


def test_context_loading_duplicate_workflow(
    initial_state, config, mock_mcp
):

    initial_state["existing_proposals"][0][
        "category"
    ] = "ROADS"

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["status"] == "REQUIRES_REVIEW"

    assert result["context_trace"] == [
        "AGENTS.md",
        "darja-proposal-clusterer/SKILL.md"
    ]

    assert (
        "quadratic-funding/SKILL.md"
        not in result["context_trace"]
    )

def test_ml_without_telemetry(
    initial_state, config, mock_mcp
):
    initial_state.pop("telemetry", None)

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["anomaly_report"]["status"] == "NOT_CHECKED"
    assert "__interrupt__" in result


@pytest.mark.parametrize(
    "ml_response, expected_status, blocked",
    [
        (
            {
                "is_anomaly": False,
                "severity": "NORMAL"
            },
            "NO_ANOMALY_DETECTED",
            False
        ),
        (
            {
                "is_anomaly": True,
                "anomaly_type": "RETARD_TRANCHE",
                "severity": "CRITICAL"
            },
            "ANOMALY_DETECTED",
            True
        ),
        (
            RuntimeError("ML service unavailable"),
            "ERROR",
            True
        ),
        (
            {"is_anomaly": "invalid"},
            "ERROR",
            True
        )
    ]
)
def test_ml_conditional_workflow(
    initial_state, config, mock_mcp,
    monkeypatch, ml_response,
    expected_status, blocked
):

    initial_state["telemetry"] = {
        "chantier_code": "TUN-ECL-001",
        "latitude": 36.80,
        "longitude": 10.18,
        "avancement_pct": 20,
        "budget_verse_pct": 60,
        "depense_jour_tnd": 3000
    }

    previous_mcp = ba.call_mcp_tool

    calls = []

    async def fake_mcp(tool_name, arguments):

        calls.append(tool_name)

        if tool_name == "detect_project_anomaly":

            assert arguments["telemetry"] == (
                initial_state["telemetry"]
            )

            if isinstance(ml_response, Exception):
                raise ml_response

            return ml_response

        return await previous_mcp(
            tool_name, arguments
        )

    monkeypatch.setattr(
        ba, "call_mcp_tool", fake_mcp
    )

    agent = ba.build_baladiya_agent()

    result = asyncio.run(
        agent.ainvoke(initial_state, config=config)
    )

    assert result["anomaly_report"]["status"] == (
        expected_status
    )

    assert "detect_project_anomaly" in calls

    if blocked:
        assert result["status"] == "REQUIRES_REVIEW"
        assert "get_municipal_budget" not in calls
        assert "calculate_quadratic_funding" not in calls
        assert "__interrupt__" not in result

    else:
        assert "get_municipal_budget" in calls
        assert "calculate_quadratic_funding" in calls
        assert "__interrupt__" in result

# Baladiya-Trust - Technical responsibilities: Melek Ferjani
