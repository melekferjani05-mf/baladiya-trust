import strawberry

from typing import Optional
from graphql import GraphQLError
from django.db.models import Prefetch

from core.models import (
    Municipality,
    AgentWorkflowResult,
)


@strawberry.type
class ZKReceiptType:
    tx_hash: str
    zk_commitment_hash: str
    contract_address: str
    block_number: int
    mode: str
    verified: bool
    test_network_only: bool
    funds_released: bool


@strawberry.type
class AgentExecutionType:
    id: strawberry.ID
    thread_id: str
    human_decision: str
    policy_compliant: bool
    anomaly_status: Optional[str]
    municipal_matching: Optional[float]
    total_funding: Optional[float]
    tx_hash: Optional[str]
    zk_receipt: Optional[ZKReceiptType]


@strawberry.type
class ProposalType:
    id: strawberry.ID
    title: str
    description: str
    category: str
    location: str
    status: str
    estimated_cost: float
    votes_count: int
    total_contributions: float
    agent_executions: list[AgentExecutionType]


@strawberry.type
class MunicipalBudgetType:
    id: strawberry.ID
    fiscal_year: int
    total_envelope: float
    committed_amount: float
    available_amount: float


@strawberry.type
class MunicipalityType:
    id: strawberry.ID
    name: str
    governorate: str
    budgets: list[MunicipalBudgetType]
    proposals: list[ProposalType]


def authorized_municipalities(info):

    context = info.context

    request = (
        context.get("request")
        if isinstance(context, dict)
        else getattr(context, "request", None)
    )

    user = getattr(request, "user", None)

    if not user or not user.is_authenticated:
        raise GraphQLError("Authentication required.")

    if user.role not in (
        "NATIONAL_ADMIN",
        "REGIONAL_AUDITOR",
        "AGENT_SERVICE",
    ):
        raise GraphQLError("Access denied.")

    queryset = Municipality.objects.all()

    if user.role == "REGIONAL_AUDITOR":
        queryset = queryset.filter(
            governorate__iexact=user.governorate
        )

    return queryset.order_by("name", "id").prefetch_related(
        "budgets__projects",
        "proposals__votes",
        "proposals__contributions",
        Prefetch(
            "proposals__agent_results",
            queryset=AgentWorkflowResult.objects.order_by(
                "-created_at", "-id"
            )
        )
    )


def serialize_receipt(result):

    receipt = result.zk_receipt or {}

    if (
        not result.tx_hash
        or receipt.get("verified") is not True
        or receipt.get("mode") != "ON_CHAIN_ANVIL"
        or receipt.get("tx_hash") != result.tx_hash
    ):
        return None

    return ZKReceiptType(
        tx_hash=result.tx_hash,
        zk_commitment_hash=receipt["zk_commitment_hash"],
        contract_address=receipt["contract_address"],
        block_number=receipt["block_number"],
        mode=receipt["mode"],
        verified=True,
        test_network_only=receipt.get("test_network_only") is True,
        funds_released=receipt.get("funds_released") is True,
    )


def serialize_execution(result):

    project = result.funding_result.get(
        "projects", {}
    ).get(str(result.proposal_id), {})

    matching = project.get("approved_matching")
    total = project.get("total_funding")

    return AgentExecutionType(
        id=str(result.pk),
        thread_id=result.thread_id,
        human_decision=result.human_decision,
        policy_compliant=(
            result.policy_report.get("compliant") is True
        ),
        anomaly_status=result.anomaly_report.get("status"),
        municipal_matching=(
            float(matching) if matching is not None else None
        ),
        total_funding=(
            float(total) if total is not None else None
        ),
        tx_hash=result.tx_hash,
        zk_receipt=serialize_receipt(result),
    )


def serialize_proposal(proposal):

    contributions = sum(
        item.amount
        for item in proposal.contributions.all()
    )

    return ProposalType(
        id=str(proposal.pk),
        title=proposal.title,
        description=proposal.description,
        category=proposal.category,
        location=proposal.location,
        status=proposal.status,
        estimated_cost=float(proposal.estimated_cost),
        votes_count=len(list(proposal.votes.all())),
        total_contributions=float(contributions),
        agent_executions=[
            serialize_execution(item)
            for item in proposal.agent_results.all()
        ],
    )


def serialize_budget(budget):

    committed = sum(
        item.budget_allocated
        for item in budget.projects.all()
    )

    return MunicipalBudgetType(
        id=str(budget.pk),
        fiscal_year=budget.fiscal_year,
        total_envelope=float(budget.total_envelope),
        committed_amount=float(committed),
        available_amount=float(
            budget.total_envelope - committed
        ),
    )


def serialize_municipality(municipality):

    return MunicipalityType(
        id=str(municipality.pk),
        name=municipality.name,
        governorate=municipality.governorate,
        budgets=[
            serialize_budget(item)
            for item in municipality.budgets.all()
        ],
        proposals=[
            serialize_proposal(item)
            for item in municipality.proposals.all()
        ],
    )



@strawberry.type
class TelemetryInspectionType:
    chantier_code: str
    governorate: str
    latitude: float
    longitude: float
    is_anomaly: bool
    anomaly_type: str
    severity: str
    data_source: str
    received_at: str


@strawberry.type
class Query:

    @strawberry.field
    def municipalities(
        self,
        info: strawberry.Info,
        governorate: Optional[str] = None,
    ) -> list[MunicipalityType]:

        queryset = authorized_municipalities(info)

        if governorate:
            queryset = queryset.filter(
                governorate__iexact=governorate
            )

        return [
            serialize_municipality(item)
            for item in queryset
        ]

    @strawberry.field
    def municipality(
        self,
        info: strawberry.Info,
        name: str,
    ) -> Optional[MunicipalityType]:

        queryset = authorized_municipalities(info)

        matches = list(
            queryset.filter(name__iexact=name)[:2]
        )

        if len(matches) > 1:
            raise GraphQLError("Ambiguous municipality name.")

        if not matches:
            return None

        return serialize_municipality(matches[0])



    @strawberry.field
    def telemetry_inspections(
        self,
        info: strawberry.Info
    ) -> list[TelemetryInspectionType]:

        import math

        from django.db.models import OuterRef, Subquery
        from core.models import ChantierTelemetryReading

        request = info.context.get("request")
        user = getattr(request, "user", None)

        if not user or not user.is_authenticated:
            raise GraphQLError("Authentication required.")

        if user.role not in (
            "NATIONAL_ADMIN",
            "REGIONAL_AUDITOR",
            "AGENT_SERVICE"
        ):
            raise GraphQLError("Access denied.")

        queryset = ChantierTelemetryReading.objects.all()

        if user.role == "REGIONAL_AUDITOR":
            queryset = queryset.filter(
                governorate__iexact=user.governorate
            )

        latest = queryset.filter(
            chantier_code=OuterRef("chantier_code"),
            governorate=OuterRef("governorate")
        ).order_by("-received_at", "-id")

        rows = queryset.filter(
            pk=Subquery(latest.values("pk")[:1])
        ).order_by("governorate", "chantier_code")

        inspections = []

        for item in rows:

            try:
                lat = float(item.packet["latitude"])
                lon = float(item.packet["longitude"])

            except (KeyError, TypeError, ValueError):
                continue

            if not (
                math.isfinite(lat)
                and math.isfinite(lon)
                and -90 <= lat <= 90
                and -180 <= lon <= 180
            ):
                continue

            inspections.append(
                TelemetryInspectionType(
                    chantier_code=item.chantier_code,
                    governorate=item.governorate,
                    latitude=lat,
                    longitude=lon,
                    is_anomaly=item.is_anomaly,
                    anomaly_type=item.anomaly_type,
                    severity=item.severity,
                    data_source=item.data_source,
                    received_at=item.received_at.isoformat()
                )
            )

        return inspections


schema = strawberry.Schema(query=Query)

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
