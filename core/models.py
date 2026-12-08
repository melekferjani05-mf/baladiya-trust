from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Sum


class StakeholderUser(AbstractUser):
    class Role(models.TextChoices):
        COOP_MEMBER = "COOP_MEMBER", "Citoyen"
        REGIONAL_AUDITOR = "REGIONAL_AUDITOR", "Auditeur municipal"
        NATIONAL_ADMIN = "NATIONAL_ADMIN", "Administrateur"
        AGENT_SERVICE = "AGENT_SERVICE", "Compte de service agent IA"

    role = models.CharField(max_length=24, choices=Role.choices, default=Role.COOP_MEMBER)
    governorate = models.CharField(max_length=64, db_index=True, default="Tunis")
    wallet_address = models.CharField(max_length=42, blank=True, null=True)


class Municipality(models.Model):
    name = models.CharField(max_length=120)
    governorate = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class MunicipalBudget(models.Model):
    municipality = models.ForeignKey(Municipality, on_delete=models.CASCADE, related_name="budgets")
    fiscal_year = models.PositiveIntegerField()
    total_envelope = models.DecimalField(max_digits=14, decimal_places=3, help_text="Montant en TND")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["municipality", "fiscal_year"], name="unique_budget_per_year"),
        ]

    @property
    def committed_amount(self):
        """Somme déjà engagée par les projets rattachés à ce budget."""
        total = self.projects.aggregate(total=Sum("budget_allocated"))["total"]
        return total or 0

    @property
    def available_amount(self):
        """Montant réellement disponible = enveloppe - montant déjà engagé."""
        return self.total_envelope - self.committed_amount


class Proposal(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Soumise"
        UNDER_REVIEW = "UNDER_REVIEW", "En cours d'examen"
        APPROVED = "APPROVED", "Approuvée"
        REJECTED = "REJECTED", "Rejetée"

    class Category(models.TextChoices):
        ROADS = "ROADS", "Voirie"
        LIGHTING = "LIGHTING", "Éclairage"
        WASTE = "WASTE", "Collecte des déchets"
        EDUCATION = "EDUCATION", "Éducation"

    municipality = models.ForeignKey(Municipality, on_delete=models.CASCADE, related_name="proposals")
    author = models.ForeignKey(StakeholderUser, on_delete=models.CASCADE, related_name="proposals")
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=16, choices=Category.choices, default=Category.ROADS)
    location = models.CharField(max_length=200, blank=True, default="")
    quantity = models.PositiveIntegerField(default=1)
    estimated_cost = models.DecimalField(max_digits=14, decimal_places=3)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SUBMITTED, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["municipality", "status"])]


class Vote(models.Model):
    proposal = models.ForeignKey(Proposal, on_delete=models.CASCADE, related_name="votes")
    voter = models.ForeignKey(StakeholderUser, on_delete=models.CASCADE, related_name="votes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["proposal", "voter"], name="one_vote_per_citizen"),
        ]


class Contribution(models.Model):
    proposal = models.ForeignKey(Proposal, on_delete=models.CASCADE, related_name="contributions")
    contributor = models.ForeignKey(StakeholderUser, on_delete=models.CASCADE, related_name="contributions")
    amount = models.DecimalField(max_digits=12, decimal_places=3)
    created_at = models.DateTimeField(auto_now_add=True)


class PublicWorkProject(models.Model):
    class Status(models.TextChoices):
        PLANNED = "PLANNED", "Planifié"
        IN_PROGRESS = "IN_PROGRESS", "En cours"
        COMPLETED = "COMPLETED", "Terminé"
        STALLED = "STALLED", "À l'arrêt"

    proposal = models.OneToOneField(Proposal, on_delete=models.CASCADE, related_name="project")
    budget = models.ForeignKey(
        MunicipalBudget, null=True, blank=True, on_delete=models.SET_NULL, related_name="projects"
    )
    budget_allocated = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANNED)
    started_at = models.DateField(null=True, blank=True)


class Milestone(models.Model):
    project = models.ForeignKey(PublicWorkProject, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=200)
    progress_pct = models.PositiveSmallIntegerField(default=0)
    due_date = models.DateField(null=True, blank=True)
    completed = models.BooleanField(default=False)


class AgentWorkflowResult(models.Model):
    """Résultat d'une exécution de l'agent LangGraph, avec la décision humaine."""

    class Decision(models.TextChoices):
        PENDING = "PENDING", "En attente"
        APPROVED = "APPROVED", "Approuvée"
        REJECTED = "REJECTED", "Rejetée"

    thread_id = models.CharField(max_length=64, unique=True)
    proposal = models.ForeignKey(
        Proposal, null=True, blank=True, on_delete=models.SET_NULL, related_name="agent_results"
    )
    parsed_proposal = models.JSONField(default=dict)
    funding_result = models.JSONField(default=dict)
    anomaly_report = models.JSONField(default=dict)
    policy_report = models.JSONField(default=dict)

    tx_hash = models.CharField(
        max_length=66,
        unique=True,
        null=True,
        blank=True
    )

    zk_receipt = models.JSONField(
        default=dict,
        blank=True
    )
    human_decision = models.CharField(max_length=16, choices=Decision.choices, default=Decision.PENDING)
    decided_by = models.ForeignKey(
        StakeholderUser, null=True, blank=True, on_delete=models.SET_NULL, related_name="agent_decisions"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ChantierTelemetryReading(models.Model):
    """Persist simulated construction telemetry and ML evaluations."""

    chantier_code = models.CharField(max_length=64, db_index=True)
    governorate = models.CharField(max_length=64, db_index=True)

    packet = models.JSONField(default=dict)
    evaluation = models.JSONField(default=dict)

    is_anomaly = models.BooleanField(default=False, db_index=True)
    anomaly_type = models.CharField(max_length=64)
    severity = models.CharField(max_length=16)

    data_source = models.CharField(
        max_length=32,
        default="SIMULATED_TELEMETRY"
    )

    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at", "-id"]

    def __str__(self):
        return f"{self.chantier_code} - {self.anomaly_type}"

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Jebari Mootassem
