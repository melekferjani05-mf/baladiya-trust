import os

from agent.django_api_client import DjangoAPIClient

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

    mode = os.getenv(
        "BALADIYA_DATA_MODE", "SIMULATED"
    ).strip().upper()

    if mode == "DJANGO":
        fiscal_year = int(os.environ["BALADIYA_FISCAL_YEAR"])

        budget = DjangoAPIClient().get_municipal_budget(
            municipality, fiscal_year
        )

        return {
            **budget,
            "available_budget": budget["available_amount"],
            "allowed_categories": [
                "ROADS", "LIGHTING", "WASTE", "EDUCATION"
            ],
            "requires_human_approval": True,
            "data_source": "DJANGO_REST_API",
            "category_rules_source": "APPLICATION_POLICY"
        }

    if mode != "SIMULATED":
        raise ValueError("Unknown BALADIYA_DATA_MODE")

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

    if policy["data_source"] == "DJANGO_REST_API":
        client = DjangoAPIClient()
        verified_projects = {}

        for proposal_id, contributions in projects.items():
            if not proposal_id.isdecimal():
                raise ValueError(
                    "Django mode requires numeric proposal IDs"
                )

            proposal = client.get_proposal(int(proposal_id))

            if proposal["municipality"] != policy["municipality_id"]:
                raise ValueError(
                    "Proposal belongs to another municipality"
                )

            verified = client.get_contributions(int(proposal_id))

            if sorted(contributions) != sorted(verified):
                raise ValueError(
                    "Contributions changed. Reload proposal data."
                )

            verified_projects[proposal_id] = verified

        projects = verified_projects

    result = QuadraticFundingMathSkill().allocate_budget(
        projects,
        policy["available_budget"]
    )

    result["municipality"] = policy["municipality"]
    result["requires_human_approval"] = True
    result["data_source"] = policy["data_source"]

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
    """Detect anomalies directly or retrieve a gRPC evaluation."""

    mode = telemetry.get("evaluation_mode", "DIRECT")

    if mode == "DIRECT":
        return detect_anomaly(telemetry)

    if mode == "GRPC":
        from agent.grpc_telemetry_client import evaluate_chantier

        if set(telemetry) - {"evaluation_mode", "chantier_code"}:
            raise ValueError(
                "GRPC mode expects an existing chantier identifier only"
            )

        return evaluate_chantier(
            telemetry.get("chantier_code", "")
        )

    raise ValueError("Unknown telemetry evaluation mode")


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

# Baladiya-Trust - Technical responsibilities: Houmli Rawen, Melek Ferjani
