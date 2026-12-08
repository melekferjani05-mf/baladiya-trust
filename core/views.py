from django.utils import timezone
from rest_framework import viewsets, generics
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from core.models import (
    StakeholderUser, Municipality, MunicipalBudget, Proposal, Vote,
    Contribution, PublicWorkProject, Milestone, AgentWorkflowResult,
)
from core.permissions import (
    IsCitizen, IsNationalAdmin, IsAuditorOrAdmin, IsAgentService, IsAuditorOrAdminOrAgent,
)
from core.serializers import (
    RegisterSerializer, StakeholderTokenSerializer,
    MunicipalitySerializer, MunicipalBudgetSerializer, ProposalSerializer,
    VoteSerializer, ContributionSerializer, PublicWorkProjectSerializer,
    MilestoneSerializer, AgentWorkflowResultSerializer,
)

Role = StakeholderUser.Role


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LoginView(TokenObtainPairView):
    serializer_class = StakeholderTokenSerializer
    permission_classes = [AllowAny]


class FilterByParamsMixin:
    """Filtre la liste avec les paramètres de l'URL, par exemple ?municipality=3."""
    filter_map = {}

    def get_queryset(self):
        queryset = super().get_queryset()
        for param, lookup in self.filter_map.items():
            value = self.request.query_params.get(param)
            if value:
                queryset = queryset.filter(**{lookup: value})
        return queryset


class ReadAllWriteRestrictedMixin:
    """Tout utilisateur connecté peut lire ; seul write_permission_class peut écrire."""
    write_permission_class = IsNationalAdmin

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [self.write_permission_class()]


class MunicipalityViewSet(ReadAllWriteRestrictedMixin, viewsets.ModelViewSet):
    queryset = Municipality.objects.all()
    serializer_class = MunicipalitySerializer


class MunicipalBudgetViewSet(FilterByParamsMixin, ReadAllWriteRestrictedMixin, viewsets.ModelViewSet):
    queryset = MunicipalBudget.objects.all()
    serializer_class = MunicipalBudgetSerializer
    filter_map = {"municipality": "municipality_id", "fiscal_year": "fiscal_year"}


class ProposalViewSet(FilterByParamsMixin, viewsets.ModelViewSet):
    queryset = Proposal.objects.all()
    serializer_class = ProposalSerializer
    filter_map = {
        "id": "id",
        "municipality": "municipality_id",
        "category": "category",
        "status": "status",
    }

    def get_permissions(self):
        if self.action == "create":
            return [IsCitizen()]
        if self.action in ("update", "partial_update", "destroy", "set_status"):
            return [IsAuditorOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=["post"])
    def set_status(self, request, pk=None):
        """Seul un auditeur ou un administrateur change le statut d'une proposition."""
        proposal = self.get_object()
        new_status = request.data.get("status")
        if new_status not in Proposal.Status.values:
            raise ValidationError({"status": "Statut invalide."})
        proposal.status = new_status
        proposal.save(update_fields=["status"])
        return Response(self.get_serializer(proposal).data)


class VoteViewSet(FilterByParamsMixin, viewsets.ModelViewSet):
    queryset = Vote.objects.all()
    serializer_class = VoteSerializer
    http_method_names = ["get", "post", "head", "options"]
    filter_map = {"proposal": "proposal_id"}

    def get_permissions(self):
        if self.action == "create":
            return [IsCitizen()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        proposal = serializer.validated_data["proposal"]
        if Vote.objects.filter(proposal=proposal, voter=self.request.user).exists():
            raise ValidationError("Vous avez déjà voté pour cette proposition.")
        serializer.save(voter=self.request.user)


class ContributionViewSet(FilterByParamsMixin, viewsets.ModelViewSet):
    queryset = Contribution.objects.all()
    serializer_class = ContributionSerializer
    filter_map = {"proposal": "proposal_id"}

    def _check_owner(self, contribution):
        user = self.request.user
        if contribution.contributor_id != user.id and user.role != Role.NATIONAL_ADMIN:
            raise PermissionDenied("Vous ne pouvez modifier que vos propres contributions.")

    def perform_create(self, serializer):
        serializer.save(contributor=self.request.user)

    def perform_update(self, serializer):
        self._check_owner(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._check_owner(instance)
        instance.delete()


class PublicWorkProjectViewSet(FilterByParamsMixin, ReadAllWriteRestrictedMixin, viewsets.ModelViewSet):
    queryset = PublicWorkProject.objects.all()
    serializer_class = PublicWorkProjectSerializer
    write_permission_class = IsAuditorOrAdmin
    filter_map = {
        "municipality": "proposal__municipality_id",
        "proposal": "proposal_id",
        "budget": "budget_id",
        "fiscal_year": "budget__fiscal_year",
    }


class MilestoneViewSet(FilterByParamsMixin, ReadAllWriteRestrictedMixin, viewsets.ModelViewSet):
    queryset = Milestone.objects.all()
    serializer_class = MilestoneSerializer
    write_permission_class = IsAuditorOrAdmin
    filter_map = {"project": "project_id"}


class AgentWorkflowResultViewSet(FilterByParamsMixin, viewsets.ModelViewSet):
    """
    L'agent LangGraph crée son résultat (POST) puis le reprend quand human_decision
    n'est plus PENDING. Le responsable valide via POST .../decide/.
    """
    queryset = AgentWorkflowResult.objects.all()
    serializer_class = AgentWorkflowResultSerializer
    http_method_names = ["get", "post", "head", "options"]
    filter_map = {"thread_id": "thread_id", "proposal": "proposal_id", "human_decision": "human_decision"}

    def get_permissions(self):
        if self.action in ("create", "settlement"):
            return [IsAgentService()]
        if self.action in ("list", "retrieve"):
            return [IsAuditorOrAdminOrAgent()]
        return [IsAuditorOrAdmin()]  # decide

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        result = self.get_object()
        if result.human_decision != AgentWorkflowResult.Decision.PENDING:
            raise ValidationError("Cette décision a déjà été prise.")
        decision = request.data.get("human_decision")
        if decision not in (AgentWorkflowResult.Decision.APPROVED, AgentWorkflowResult.Decision.REJECTED):
            raise ValidationError({"human_decision": "Valeur attendue : APPROVED ou REJECTED."})

        result.human_decision = decision
        result.decided_by = request.user
        result.decided_at = timezone.now()
        result.save()

        if result.proposal is not None:
            result.proposal.status = decision
            result.proposal.save(update_fields=["status"])

        return Response(self.get_serializer(result).data)

    @action(detail=True, methods=["post"])
    def settlement(self, request, pk=None):
        from django.db import transaction, IntegrityError
        from core.blockchain_receipts import verify_settlement_receipt

        tx_hash = request.data.get("tx_hash")

        if not isinstance(tx_hash, str):
            raise ValidationError("Transaction hash required.")

        tx_hash = tx_hash.lower()
        current = self.get_object()

        try:
            with transaction.atomic():

                result = AgentWorkflowResult.objects.select_for_update().get(
                    pk=current.pk
                )

                if result.human_decision != "APPROVED":
                    raise ValidationError("Human approval required.")

                if result.tx_hash:

                    if result.tx_hash == tx_hash:
                        return Response(
                            self.get_serializer(result).data
                        )

                    raise ValidationError(
                        "A settlement is already registered."
                    )

                try:
                    receipt = verify_settlement_receipt(
                        result, tx_hash
                    )

                except Exception as exc:
                    raise ValidationError(
                        "Blockchain receipt verification failed."
                    ) from exc

                result.tx_hash = receipt["tx_hash"]
                result.zk_receipt = receipt

                result.save(
                    update_fields=["tx_hash", "zk_receipt"]
                )

        except IntegrityError as exc:
            raise ValidationError(
                "Transaction already registered."
            ) from exc

        return Response(self.get_serializer(result).data)

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Jebari Mootassem
