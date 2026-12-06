from backend.tunisovereign_core.baladiya_ml import detect_anomaly
from mcp.server.fastmcp import FastMCP

from agent.skills.darja_proposal_clusterer import (
    DarjaProposalClustererSkill
)
from agent.skills.quadratic_funding import (
    QuadraticFundingMathSkill
)
from agent.skills.project_cost_estimator import (
    ProjectCostEstimator
)
from agent.skills.proposal_deduplication import (
    ProposalDeduplicator
)
from agent.skill_context_loader import SkillContextLoader

from agent.skills.tunisovereign_skills import (
    ZKSoulboundResidencyVoterSkill
)


mcp = FastMCP("BaladiyaTreasuryMCP")


MUNICIPAL_POLICIES = {
    "Kasserine": {
        "available_budget": 50000,
        "currency": "TND",
        "allowed_categories": [
            "ROADS", "LIGHTING", "WASTE", "EDUCATION"
        ],
        "requires_human_approval": True,
        "data_source": "SIMULATED"
    },
    "Tunis": {
        "available_budget": 100000,
        "currency": "TND",
        "allowed_categories": [
            "ROADS", "LIGHTING", "WASTE", "EDUCATION"
        ],
        "requires_human_approval": True,
        "data_source": "SIMULATED"
    }
}


# ==========================
# MCP RESOURCES
# ==========================

@mcp.resource("baladiya://municipality/{municipality}/budget-policy")
def get_municipal_policy(municipality: str) -> dict:
    """Return the municipal budget and funding rules."""

    municipality = municipality.strip().title()

    if municipality not in MUNICIPAL_POLICIES:
        raise ValueError("Unknown municipality")

    return {
        "municipality": municipality,
        **MUNICIPAL_POLICIES[municipality]
    }

@mcp.resource("baladiya://public-works/unit-costs")
def get_public_works_unit_costs() -> dict:
    """Return simulated reference costs for public works."""

    return {
        "currency": "TND",
        "data_source": "SIMULATED",
        "requires_human_review": True,
        "unit_costs": {
            category: ProjectCostEstimator().estimate(
                category, 1
            )
            for category in [
                "ROADS",
                "LIGHTING",
                "WASTE",
                "EDUCATION"
            ]
        }
    }





# ==========================
# MCP TOOLS
# ==========================

@mcp.tool()
def get_municipal_budget(municipality: str) -> dict:
    """Consult the available municipal budget."""

    return get_municipal_policy(municipality)


@mcp.tool()
def analyze_citizen_proposal(
    text: str,
    municipality: str
) -> dict:
    """Analyze a citizen proposal in Tunisian Darja."""

    return DarjaProposalClustererSkill().execute_semantic(
        text, municipality
    )


@mcp.tool()
def calculate_quadratic_funding(
    projects: dict[str, list[float]],
    municipality: str
) -> dict:
    """Simulate quadratic funding for municipal projects."""

    policy = get_municipal_policy(municipality)

    result = QuadraticFundingMathSkill().allocate_budget(
        projects,
        policy["available_budget"]
    )

    result["municipality"] = policy["municipality"]
    result["requires_human_approval"] = True
    result["data_source"] = "SIMULATED"

    return result


@mcp.tool()
def estimate_project_cost(
    category: str,
    quantity: float
) -> dict:
    """Estimate a public works project cost."""

    return ProjectCostEstimator().estimate(
        category, quantity
    )


@mcp.tool()
def compare_citizen_proposals(
    proposal_a: dict,
    proposal_b: dict
) -> dict:
    """Detect potential duplicate citizen proposals."""

    return ProposalDeduplicator().compare(
        proposal_a, proposal_b
    )


# ==========================
# MCP PROMPTS
# ==========================

@mcp.prompt()
def municipal_auditor_prompt(municipality: str) -> str:
    """System instructions for the municipal AI agent."""

    return (
        f"You are the Baladiya-Trust municipal AI "
        f"auditor for {municipality}, Tunisia. "
        "Understand citizen proposals in Tunisian Darja. "
        "Detect potential duplicate proposals. "
        "Estimate project costs using the provided tools. "
        "Respect the municipal budget constraints. "
        "Apply quadratic funding fairly. "
        "Never invent financial or geographic data. "
        "Require human approval before any financial "
        "decision or release of public funds. "
        "Never treat simulated data as official data."
    )


@mcp.tool()
def detect_project_anomaly(telemetry: dict) -> dict:
    """Detect anomalies in municipal construction projects."""

    return detect_anomaly(telemetry)


@mcp.tool()
def simulate_residency_vote(
    citizen_id: str,
    municipality: str,
    proposal_id: str,
    residency_verified: bool
) -> dict:
    """Simulate a citizen residency vote without blockchain transactions."""

    if not citizen_id.startswith("DEMO-"):
        raise ValueError("Only demonstration identifiers are allowed")

    if not municipality.strip() or not proposal_id.strip():
        raise ValueError("Municipality and proposal ID are required")

    loader = SkillContextLoader()

    loader.activate_skill(
        "zk-soulbound-residency-voter"
    )

    if residency_verified is not True:
        return {
            "eligible": False,
            "status": "RESIDENCY_REJECTED",
            "simulation_only": True
        }

    skill = ZKSoulboundResidencyVoterSkill()

    # Explicit local simulation: no blockchain transaction.
    skill.client.w3 = None

    result = skill.execute(
        citizen_id=citizen_id,
        municipality=municipality,
        proposal_id=proposal_id,
        residency_verified=residency_verified
    )

    return {
        **result,
        "status": "SIMULATED_VOTE_ACCEPTED",
        "simulation_only": True,
        "persistent_duplicate_check": False,
        "context_trace": [
            "zk-soulbound-residency-voter/SKILL.md"
        ]
    }


# ==========================
# SERVER STARTUP
# ==========================

if __name__ == "__main__":
    mcp.run(transport="stdio")
