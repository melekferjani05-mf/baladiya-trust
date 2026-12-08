import asyncio
import json
import os
import sys

from agent.skill_context_loader import SkillContextLoader
from agent.blockchain_settlement import (
    blockchain_settlement_node,
    route_after_human_approval
)

from typing import TypedDict
from pprint import pprint

from langgraph.graph import StateGraph, START, END

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent.skills.voice_transcription import VoiceTranscriber

from copy import deepcopy
from decimal import Decimal, InvalidOperation, ROUND_DOWN

from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver


# ==========================
# AGENT STATE
# ==========================

class BaladiyaAgentState(TypedDict, total=False):
    thread_id: str
    municipality: str
    darja_input: str
    audio_path: str
    quantity: float
    project_id: str
    contributions: list[float]
    funding_result: dict
    location: str
    existing_proposals: list[dict]
    deduplication_report: dict
    policy_report: dict
    correction_attempts: int
    original_funding_result: dict
    human_decision: dict
    zk_receipt: dict
    skill_registry: dict
    context_trace: list[str]
    global_context_size: int

    transcription: dict
    parsed_proposal: dict
    municipal_policy: dict
    cost_estimation: dict
    telemetry: dict
    anomaly_report: dict

    skills_trace: list[str]
    status: str
    final_explanation: str



# ==========================
# REAL MCP CLIENT
# ==========================

async def _call_mcp_tool(
    tool_name: str,
    arguments: dict
) -> dict:

    server_env = {}

    if os.environ.get("GROQ_API_KEY"):
        server_env["GROQ_API_KEY"] = (
            os.environ["GROQ_API_KEY"]
        )

    for variable in (
        "BALADIYA_DATA_MODE",
        "BALADIYA_FISCAL_YEAR",
        "DJANGO_API_URL",
        "DJANGO_AGENT_USERNAME",
        "DJANGO_AGENT_PASSWORD",
    ):
        if variable in os.environ:
            server_env[variable] = os.environ[variable]

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.baladiya_mcp"],
        env=server_env
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:

            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments=arguments
            )

            if result.isError:
                raise RuntimeError(
                    f"MCP tool failed: {tool_name}"
                )

            return json.loads(result.content[0].text)


async def call_mcp_tool(
    tool_name: str,
    arguments: dict
) -> dict:

    if sys.platform == "win32":

        def run_mcp():
            return asyncio.run(
                _call_mcp_tool(tool_name, arguments),
                loop_factory=asyncio.ProactorEventLoop
            )

        return await asyncio.to_thread(run_mcp)

    return await _call_mcp_tool(
        tool_name, arguments
    )





# ==========================
# NODE 1: INTAKE
# ==========================

async def intake_node(state: BaladiyaAgentState) -> dict:

    municipality = state.get(
        "municipality", ""
    ).strip().title()

    if not municipality:
        raise ValueError("Municipality is required")

    text = state.get("darja_input", "").strip()
    audio_path = state.get("audio_path")

    trace = ["Intake"]
    transcription = {}

    if text and audio_path:
        raise ValueError(
            "Provide either text or audio, not both"
        )

    if audio_path:
        transcription = await asyncio.to_thread(
            VoiceTranscriber().transcribe,
            audio_path
        )

        text = transcription["transcribed_text"]

        trace.append("VoiceTranscriber")

    if not text:
        raise ValueError("Citizen proposal is empty")
    loader = SkillContextLoader()
    global_context = loader.load_global_context()
    registry = loader.discover_skills()

    
    return {
        "municipality": municipality,
        "darja_input": text,
        "transcription": transcription,
        "skills_trace": trace,
        "skill_registry": registry,
        "global_context_size": len(global_context),
        "context_trace": ["AGENTS.md"],
        "status": "RECEIVED"
    }



# ==========================
# NODE 2: PROPOSAL ANALYSIS
# ==========================


async def analysis_node(state: BaladiyaAgentState) -> dict:

    loader = SkillContextLoader()

    loader.activate_skill(
        "darja-proposal-clusterer"
    )

    result = await call_mcp_tool(
        "analyze_citizen_proposal",
        {
            "text": state["darja_input"],
            "municipality": state["municipality"]
        }
    )

    return {
        "parsed_proposal": result,
        "context_trace": state["context_trace"] + [
            "darja-proposal-clusterer/SKILL.md"
        ],
        "skills_trace": state["skills_trace"] + [
            "FastMCP::analyze_citizen_proposal"
        ],
        "status": "ANALYZED"
    }


async def anomaly_detection_node(
    state: BaladiyaAgentState
) -> dict:

    telemetry = state.get("telemetry")

    if telemetry is None:
        return {
            "anomaly_report": {
                "status": "NOT_CHECKED",
                "is_anomaly": None,
                "reason": "No construction telemetry provided"
            },
            "skills_trace": state["skills_trace"] + [
                "AnomalyDetection::Skipped"
            ]
        }

    try:
        result = await call_mcp_tool(
            "detect_project_anomaly",
            {
                "telemetry": telemetry
            }
        )

        if type(result.get("is_anomaly")) is not bool:
            raise ValueError("Invalid ML response")

    except Exception:
        return {
            "anomaly_report": {
                "status": "ERROR",
                "is_anomaly": None
            },
            "skills_trace": state["skills_trace"] + [
                "AnomalyDetection::Error"
            ],
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "ML verification failed. "
                "Human review is required."
            )
        }

    trace = state["skills_trace"] + [
        "FastMCP::detect_project_anomaly"
    ]

    if result["is_anomaly"]:
        return {
            "anomaly_report": {
                **result,
                "status": "ANOMALY_DETECTED"
            },
            "skills_trace": trace,
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Anomaly detected: "
                f"{result.get('anomaly_type')}. "
                "Human review is required."
            )
        }

    return {
        "anomaly_report": {
            **result,
            "status": "NO_ANOMALY_DETECTED"
        },
        "skills_trace": trace
    }

def route_after_anomaly(state: BaladiyaAgentState) -> str:

    report = state.get("anomaly_report", {})

    if report.get("status") in (
        "NOT_CHECKED",
        "NO_ANOMALY_DETECTED"
    ):
        return "continue"

    return "review"



# ==========================
# NODE 3: MUNICIPAL BUDGET
# ==========================

async def budget_node(state: BaladiyaAgentState) -> dict:

    result = await call_mcp_tool(
        "get_municipal_budget",
        {
            "municipality": state["municipality"]
        }
    )

    return {
        "municipal_policy": result,
        "skills_trace": state["skills_trace"] + [
            "FastMCP::get_municipal_budget"
        ],
        "status": "BUDGET_CHECKED"
    }


# ==========================
# NODE 4: COST ESTIMATION
# ==========================

async def estimation_node(state: BaladiyaAgentState) -> dict:

    category = state["parsed_proposal"]["category"]

    allowed_categories = state[
        "municipal_policy"
    ]["allowed_categories"]

    if category not in allowed_categories:
        return {
            "cost_estimation": {},
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Unsupported project category. "
                "Human review required."
            )
        }

    if "quantity" not in state:
        return {
            "cost_estimation": {},
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Project quantity is missing."
            )
        }

    result = await call_mcp_tool(
        "estimate_project_cost",
        {
            "category": category,
            "quantity": state["quantity"]
        }
    )

    return {
        "cost_estimation": result,
        "skills_trace": state["skills_trace"] + [
            "FastMCP::estimate_project_cost"
        ],
        "status": "ESTIMATED",
        "final_explanation": (
            f"Municipality: {state['municipality']}. "
            f"Category: {category}. "
            f"Estimated cost: "
            f"{result['estimated_cost']} TND. "
            "Simulated estimation. "
            "Human approval is required."
        )
    }


# ==========================
# NODE 5: QUADRATIC FUNDING
# ==========================

async def funding_node(state: BaladiyaAgentState) -> dict:

    if state["status"] != "ESTIMATED":
        return {"funding_result": {}}

    project_id = state.get("project_id")
    contributions = state.get("contributions")

    if not project_id or contributions is None:
        return {
            "funding_result": {},
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Project ID or citizen contributions missing."
            )
        }
    loader = SkillContextLoader()
    loader.activate_skill(
        "quadratic-funding"
    )
    result = await call_mcp_tool(
        "calculate_quadratic_funding",
        {
            "projects": {
                project_id: contributions
            },
            "municipality": state["municipality"]
        }
    )

    project = result["projects"][project_id]

    estimated_cost = state[
        "cost_estimation"
    ]["estimated_cost"]

    funding_gap = round(
        max(
            0.0,
            estimated_cost - project["total_funding"]
        ),
        2
    )

    result["estimated_project_cost"] = estimated_cost
    result["funding_gap"] = funding_gap

    return {
        "funding_result": result,
        "context_trace": state["context_trace"] + [
            "quadratic-funding/SKILL.md"
        ],
        "skills_trace": state["skills_trace"] + [
            "FastMCP::calculate_quadratic_funding"
        ],
        "status": "FUNDING_CALCULATED",
        "final_explanation": (
            f"Municipality: {state['municipality']}. "
            f"Project: {project_id}. "
            f"Estimated cost: {estimated_cost} TND. "
            f"Citizen contributions: "
            f"{project['total_contributions']} TND. "
            f"Simulated municipal matching: "
            f"{project['approved_matching']} TND. "
            f"Remaining funding gap: {funding_gap} TND. "
            "Human approval is required."
        )
    }

# ==========================
# NODE 6: DEDUPLICATION
# ==========================

async def deduplication_node(
    state: BaladiyaAgentState
) -> dict:

    trace = state["skills_trace"] + [
        "Deduplication"
    ]

    existing_proposals = state.get(
        "existing_proposals"
    )

    if (
        existing_proposals is None
        or not state.get("location", "").strip()
        or not state.get("project_id")
    ):
        return {
            "deduplication_report": {
                "status": "NOT_CHECKED",
                "requires_human_review": True
            },
            "skills_trace": trace,
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Deduplication data is missing."
            )
        }

    current_proposal = {
        "id": state["project_id"],
        "municipality": state["municipality"],
        "category": state["parsed_proposal"]["category"],
        "location": state["location"],
        "original_text": state["darja_input"]
    }

    comparisons = []
    potential_duplicates = []
    requires_review = False

    for proposal in existing_proposals:

        if proposal.get("id") == current_proposal["id"]:
            continue

        result = await call_mcp_tool(
            "compare_citizen_proposals",
            {
                "proposal_a": current_proposal,
                "proposal_b": proposal
            }
        )

        trace.append(
            "FastMCP::compare_citizen_proposals"
        )

        comparisons.append(result)

        if result.get("is_potential_duplicate") is True:
            potential_duplicates.append(
                proposal.get("id")
            )
            requires_review = True

        if result.get("requires_human_review") is not False:
            requires_review = True

    report = {
        "status": (
            "REVIEW_REQUIRED"
            if requires_review
            else "NO_DUPLICATE_DETECTED"
        ),
        "checked_proposals": len(comparisons),
        "potential_duplicates": potential_duplicates,
        "comparisons": comparisons,
        "requires_human_review": requires_review
    }

    if requires_review:
        return {
            "deduplication_report": report,
            "skills_trace": trace,
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Potential duplicate or uncertain comparison. "
                "Human review is required before funding."
            )
        }

    return {
        "deduplication_report": report,
        "skills_trace": trace,
        "status": "DEDUPLICATION_CHECKED"
    }


# ==========================
# CONDITIONAL ROUTING
# ==========================

def route_after_deduplication(
    state: BaladiyaAgentState
) -> str:

    if state["status"] == "DEDUPLICATION_CHECKED":
        return "continue"

    return "review"


# ==========================
# NODE 7: POLICY GATE
# ==========================

MAX_CORRECTION_ATTEMPTS = 2


def monetary_value(value):
    amount = Decimal(str(value))

    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid monetary value")

    return amount


def policy_gate_node(state: BaladiyaAgentState) -> dict:

    trace = state["skills_trace"] + ["PolicyGate"]

    attempts = state.get("correction_attempts", 0)

    if state["status"] != "FUNDING_CALCULATED":
        return {
            "policy_report": {
                "status": "NOT_CHECKED",
                "compliant": False
            },
            "skills_trace": trace
        }

    try:
        funding = state["funding_result"]

        project = funding["projects"][
            state["project_id"]
        ]

        budget = monetary_value(
            state["municipal_policy"]["available_budget"]
        )

        cost = monetary_value(
            state["cost_estimation"]["estimated_cost"]
        )

        contributions = monetary_value(
            project["total_contributions"]
        )

        matching = monetary_value(
            project["approved_matching"]
        )

        requested = monetary_value(
            project["requested_matching"]
        )

        total = monetary_value(
            project["total_funding"]
        )

        allocated = monetary_value(
            funding["total_allocated_matching"]
        )

    except (
        KeyError, TypeError, ValueError, InvalidOperation
    ):
        return {
            "policy_report": {
                "compliant": False,
                "violations": ["INVALID_FINANCIAL_DATA"],
                "correctable": False
            },
            "skills_trace": trace,
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Invalid financial data. Human review required."
            )
        }

    violations = []
    correctable = True

    category = state["parsed_proposal"]["category"]

    if category not in state[
        "municipal_policy"
    ]["allowed_categories"]:

        violations.append("CATEGORY_NOT_ALLOWED")
        correctable = False

    if abs(total - contributions - matching) > Decimal("0.005"):
        violations.append("INCONSISTENT_FUNDING")
        correctable = False

    if allocated != matching:
        violations.append("INCONSISTENT_ALLOCATION")
        correctable = False

    if contributions > cost:
        violations.append("CONTRIBUTIONS_EXCEED_COST")
        correctable = False

    if matching > requested:
        violations.append("MATCHING_EXCEEDS_REQUEST")

    if matching > budget:
        violations.append("BUDGET_EXCEEDED")

    if contributions + matching > cost:
        violations.append("PROJECT_OVERFUNDED")

    report = {
        "compliant": not violations,
        "violations": violations,
        "correctable": bool(violations) and correctable,
        "correction_attempts": attempts,
        "available_budget": float(budget),
        "estimated_cost": float(cost),
        "municipal_matching": float(matching),
        "total_funding": float(total),
        "data_source": state.get(
            "municipal_policy", {}
        ).get("data_source", "SIMULATED")
    }

    if not violations:

        return {
            "policy_report": report,
            "correction_attempts": attempts,
            "skills_trace": trace,
            "status": "POLICY_COMPLIANT",
            "final_explanation": (
                f"Policy checks passed. "
                f"Estimated cost: {cost} TND. "
                f"Citizen contributions: {contributions} TND. "
                f"Municipal matching: {matching} TND. "
                f"Total funding: {total} TND. "
                f"Correction attempts: {attempts}. "
                "Policy validation completed."
            )
        }

    if correctable and attempts < MAX_CORRECTION_ATTEMPTS:

        return {
            "policy_report": report,
            "skills_trace": trace,
            "status": "CORRECTION_REQUIRED"
        }

    return {
        "policy_report": report,
        "skills_trace": trace,
        "status": "REQUIRES_REVIEW",
        "final_explanation": (
            "Policy violations: "
            + ", ".join(violations)
            + ". Human review required."
        )
    }


# ==========================
# NODE 8: SELF-CORRECTION
# ==========================

def self_correction_node(
    state: BaladiyaAgentState
) -> dict:

    funding = deepcopy(state["funding_result"])

    project = funding["projects"][
        state["project_id"]
    ]

    cost = monetary_value(
        state["cost_estimation"]["estimated_cost"]
    )

    budget = monetary_value(
        state["municipal_policy"]["available_budget"]
    )

    contributions = monetary_value(
        project["total_contributions"]
    )

    matching = monetary_value(
        project["approved_matching"]
    )

    requested = monetary_value(
        project["requested_matching"]
    )

    remaining_cost = max(
        Decimal("0"),
        cost - contributions
    )

    corrected_matching = min(
        matching,
        requested,
        budget,
        remaining_cost
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_DOWN
    )

    total_funding = contributions + corrected_matching

    funding_gap = max(
        Decimal("0"),
        cost - total_funding
    )

    project["approved_matching"] = float(
        corrected_matching
    )

    project["total_funding"] = float(total_funding)

    funding["total_allocated_matching"] = float(
        corrected_matching
    )

    funding["remaining_budget"] = float(
        budget - corrected_matching
    )

    funding["funding_gap"] = float(funding_gap)

    funding["policy_adjusted"] = True

    funding["requires_human_approval"] = True

    return {
        "original_funding_result": state.get(
            "original_funding_result",
            state["funding_result"]
        ),
        "funding_result": funding,
        "correction_attempts": (
            state.get("correction_attempts", 0) + 1
        ),
        "skills_trace": state["skills_trace"] + [
            "SelfCorrection"
        ],
        "status": "FUNDING_CALCULATED"
    }


# ==========================
# POLICY CONDITIONAL ROUTING
# ==========================


def route_after_policy(
    state: BaladiyaAgentState
) -> str:

    if state["status"] == "CORRECTION_REQUIRED":
        return "correct"

    if state["status"] == "POLICY_COMPLIANT":
        return "approval"

    return "finish"


# ==========================
# NODE 9: HUMAN APPROVAL
# ==========================

def human_approval_node(
    state: BaladiyaAgentState
) -> dict:

    if (
        state["status"] != "POLICY_COMPLIANT"
        or state["policy_report"].get("compliant") is not True
    ):
        return {
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Policy checks must pass before approval."
            )
        }

    funding = state["funding_result"]

    project = funding["projects"][
        state["project_id"]
    ]

    decision = interrupt({
        "action": "MUNICIPAL_FUNDING_REVIEW",
        "thread_id": state["thread_id"],
        "municipality": state["municipality"],
        "project_id": state["project_id"],
        "category": state["parsed_proposal"]["category"],
        "proposal": state["darja_input"],
        "estimated_cost": state[
            "cost_estimation"
        ]["estimated_cost"],
        "citizen_contributions": project[
            "total_contributions"
        ],
        "municipal_matching": project[
            "approved_matching"
        ],
        "total_funding": project["total_funding"],
        "correction_attempts": state.get(
            "correction_attempts", 0
        ),
        "data_source": state.get(
            "municipal_policy", {}
        ).get("data_source", "SIMULATED"),
        "message": (
            "Approve or reject this simulated allocation."
        )
    })

    approved = (
        isinstance(decision, dict)
        and decision.get("approved") is True
    )

    trace = state["skills_trace"] + [
        "HumanApproval"
    ]

    if approved:
        return {
            "human_decision": {
                "approved": True,
                **({
                    "reviewer_id": decision["reviewer_id"],
                    "reviewed_at": decision["reviewed_at"]
                } if decision.get("reviewer_id")
                and decision.get("reviewed_at") else {}),
                "simulation_only": True,
                "funds_released": False
            },
            "skills_trace": trace,
            "status": "HUMAN_APPROVED",
            "final_explanation": (
                state["final_explanation"]
                + " Human approval received. "
                "Simulation approved. "
                "No real funds have been released."
            )
        }

    return {
        "human_decision": {
            "approved": False,
            "simulation_only": True,
            "funds_released": False
        },
        "skills_trace": trace,
        "status": "HUMAN_REJECTED",
        "final_explanation": (
            "The simulated funding allocation "
            "was rejected by the human reviewer. "
            "No funds have been released."
        )
    }

# ==========================
# LANGGRAPH WORKFLOW
# ==========================


def build_baladiya_agent(
    checkpointer=None,
    *,
    enable_settlement=False
):

    graph = StateGraph(BaladiyaAgentState)

    graph.add_node("intake", intake_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("deduplication", deduplication_node)
    graph.add_node("anomaly_detection", anomaly_detection_node)
    graph.add_node("budget", budget_node)
    graph.add_node("estimation", estimation_node)
    graph.add_node("funding", funding_node)
    graph.add_node("policy_gate", policy_gate_node)
    graph.add_node("self_correction", self_correction_node)
    graph.add_node("human_approval", human_approval_node)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "analysis")
    graph.add_edge("analysis", "deduplication")


    graph.add_conditional_edges(
        "deduplication",
        route_after_deduplication,
        {
            "continue": "anomaly_detection",
            "review": END
        }
    )

    graph.add_conditional_edges(
        "anomaly_detection",
        route_after_anomaly,
        {
            "continue": "budget",
            "review": END
        }
    )


    graph.add_edge("budget", "estimation")
    graph.add_edge("estimation", "funding")
    graph.add_edge("funding", "policy_gate")

    graph.add_conditional_edges(
        "policy_gate",
        route_after_policy,
        {
            "correct": "self_correction",
            "approval": "human_approval",
            "finish": END
        }
    )

    graph.add_edge(
        "self_correction",
        "policy_gate"
    )

    if enable_settlement:
        graph.add_node(
            "blockchain_settlement",
            blockchain_settlement_node
        )

        graph.add_conditional_edges(
            "human_approval",
            route_after_human_approval,
            {
                "settlement": "blockchain_settlement",
                "finish": END
            }
        )

        graph.add_edge("blockchain_settlement", END)

    else:
        graph.add_edge("human_approval", END)

    if checkpointer is None:
        checkpointer = InMemorySaver()

    return graph.compile(
        checkpointer=checkpointer
    )


# ==========================
# DEMONSTRATION
# ==========================


async def main():

    agent = build_baladiya_agent()

    initial_state: BaladiyaAgentState = {
        "thread_id": "baladiya-001",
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

    config = {
        "configurable": {
            "thread_id": initial_state["thread_id"]
        }
    }

    result = await agent.ainvoke(
        initial_state,
        config=config
    )

    if result.get("__interrupt__"):

        print("\n===== HUMAN APPROVAL REQUIRED =====\n")

        for pending in result["__interrupt__"]:
            pprint(pending.value)

        answer = ""

        while answer not in ("yes", "no"):
            answer = input(
                "\nApprove simulated funding? (yes/no): "
            ).strip().lower()

        result = await agent.ainvoke(
            Command(
                resume={
                    "approved": answer == "yes"
                }
            ),
            config=config
        )

    print("\n===== BALADIYA AGENT RESULT =====\n")

    pprint(result)

    print("\n===== FINAL EXPLANATION =====\n")

    print(result["final_explanation"])


if __name__ == "__main__":
    asyncio.run(main())

# Baladiya-Trust - Technical responsibilities: Houmli Rawen, Melek Ferjani, Jebari Mootassem
