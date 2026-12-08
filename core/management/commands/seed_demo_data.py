import os
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import (
    StakeholderUser,
    Municipality,
    MunicipalBudget,
    Proposal,
    Contribution,
    Vote,
)


class Command(BaseCommand):

    help = "Initialize Baladiya-Trust demonstration data."

    @transaction.atomic
    def handle(self, *args, **options):

        def create_user(username, role, password=None):

            user, created = StakeholderUser.objects.get_or_create(
                username=username,
                defaults={
                    "role": role,
                    "governorate": "Kasserine",
                }
            )

            if not created:
                if user.role != role or user.governorate != "Kasserine":
                    raise CommandError("Existing user has incompatible attributes.")

            if created:
                if password:
                    user.set_password(password)
                else:
                    user.set_unusable_password()

                user.save()

            return user

        def required_env(name):

            value = os.getenv(name)

            if not value:
                raise CommandError(f"Missing environment variable: {name}")

            return value

        create_user(
            "demo_admin",
            StakeholderUser.Role.NATIONAL_ADMIN,
            required_env("DEMO_ADMIN_PASSWORD")
        )

        create_user(
            "demo_auditor",
            StakeholderUser.Role.REGIONAL_AUDITOR,
            required_env("DEMO_AUDITOR_PASSWORD")
        )

        create_user(
            required_env("DJANGO_AGENT_USERNAME"),
            StakeholderUser.Role.AGENT_SERVICE,
            required_env("DJANGO_AGENT_PASSWORD")
        )

        citizens = [
            create_user(
                f"demo_citizen_{i}",
                StakeholderUser.Role.COOP_MEMBER
            )
            for i in range(1, 4)
        ]

        municipality, _ = Municipality.objects.get_or_create(
            name="Municipalite de Kasserine",
            governorate="Kasserine"
        )

        budget, _ = MunicipalBudget.objects.get_or_create(
            municipality=municipality,
            fiscal_year=2026,
            defaults={
                "total_envelope": Decimal("50000")
            }
        )

        proposal, _ = Proposal.objects.get_or_create(
            municipality=municipality,
            author=citizens[0],
            title="Rehabilitation route - Demo Baladiya",
            defaults={
                "description": (
                    "Nhebou nsal7ou el kayess fi Kasserine."
                ),
                "category": Proposal.Category.ROADS,
                "location": "Kasserine",
                "quantity": 100,
                "estimated_cost": Decimal("4500"),
                "status": Proposal.Status.SUBMITTED
            }
        )

        for citizen in citizens:

            Contribution.objects.get_or_create(
                proposal=proposal,
                contributor=citizen,
                defaults={
                    "amount": Decimal("1000")
                }
            )

            Vote.objects.get_or_create(
                proposal=proposal,
                voter=citizen
            )

        self.stdout.write(
            self.style.SUCCESS(
                "SUCCESS: Baladiya-Trust demo data initialized"
            )
        )

        self.stdout.write(f"Municipality: {municipality.name}")
        self.stdout.write(f"Budget: {budget.total_envelope} TND")
        self.stdout.write(f"Proposal ID: {proposal.pk}")
        self.stdout.write(
            f"Contributions: {proposal.contributions.count()}"
        )
        self.stdout.write(
            f"Votes: {proposal.votes.count()}"
        )

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
