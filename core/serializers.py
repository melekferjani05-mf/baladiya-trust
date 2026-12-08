from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from core.models import (
    Municipality, MunicipalBudget, Proposal, Vote,
    Contribution, PublicWorkProject, Milestone, AgentWorkflowResult,
)

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "governorate"]

    def create(self, validated_data):
        return User.objects.create_user(role=User.Role.COOP_MEMBER, **validated_data)


class StakeholderTokenSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["governorate"] = user.governorate
        return token


class MunicipalitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Municipality
        fields = "__all__"


class MunicipalBudgetSerializer(serializers.ModelSerializer):
    committed_amount = serializers.DecimalField(max_digits=14, decimal_places=3, read_only=True)
    available_amount = serializers.DecimalField(max_digits=14, decimal_places=3, read_only=True)

    class Meta:
        model = MunicipalBudget
        fields = "__all__"


class ProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proposal
        fields = "__all__"
        # Le statut ne se choisit pas à la création : seul un auditeur le change (action set_status).
        read_only_fields = ["author", "status", "created_at"]


class VoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vote
        fields = "__all__"
        read_only_fields = ["voter", "created_at"]


class ContributionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contribution
        fields = "__all__"
        read_only_fields = ["contributor", "created_at"]


class PublicWorkProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicWorkProject
        fields = "__all__"

    def validate(self, data):
        budget = data.get("budget", getattr(self.instance, "budget", None))
        amount = data.get("budget_allocated", getattr(self.instance, "budget_allocated", 0))
        if budget is not None:
            available = budget.available_amount
            # En modification, le montant déjà affecté à ce projet redevient disponible.
            if self.instance is not None and self.instance.budget_id == budget.id:
                available += self.instance.budget_allocated
            if amount > available:
                raise serializers.ValidationError("Montant supérieur au budget disponible.")
        return data


class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = "__all__"


class AgentWorkflowResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentWorkflowResult
        fields = "__all__"
        read_only_fields = [
            "human_decision",
            "decided_by",
            "decided_at",
            "created_at",
            "tx_hash",
            "zk_receipt"
        ]

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Jebari Mootassem
