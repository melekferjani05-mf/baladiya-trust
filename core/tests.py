from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from core.models import (
    StakeholderUser, Municipality, MunicipalBudget, Proposal, Vote,
    Contribution, PublicWorkProject, AgentWorkflowResult,
)

Role = StakeholderUser.Role


def make_user(username, role):
    return StakeholderUser.objects.create_user(username=username, password="motdepasse123", role=role)


class AuthTests(APITestCase):
    def test_register_creates_citizen(self):
        r = self.client.post("/api/auth/register/", {
            "username": "ali", "email": "ali@example.tn",
            "password": "motdepasse123", "governorate": "Kasserine",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        user = StakeholderUser.objects.get(username="ali")
        self.assertEqual(user.role, Role.COOP_MEMBER)
        self.assertTrue(user.check_password("motdepasse123"))

    def test_login_returns_tokens_with_role(self):
        make_user("sami", Role.REGIONAL_AUDITOR)
        r = self.client.post("/api/auth/login/", {"username": "sami", "password": "motdepasse123"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIn("access", r.data)
        self.assertIn("refresh", r.data)
        self.assertEqual(AccessToken(r.data["access"])["role"], "REGIONAL_AUDITOR")

    def test_login_with_wrong_password_fails(self):
        make_user("c2", Role.COOP_MEMBER)
        r = self.client.post("/api/auth/login/", {"username": "c2", "password": "mauvais"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)


class PermissionTests(APITestCase):
    def setUp(self):
        self.citizen = make_user("c", Role.COOP_MEMBER)
        self.auditor = make_user("a", Role.REGIONAL_AUDITOR)
        self.admin = make_user("adm", Role.NATIONAL_ADMIN)
        self.municipality = Municipality.objects.create(name="Kasserine Centre", governorate="Kasserine")

    def test_citizen_cannot_create_municipality(self):
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/municipalities/", {"name": "X", "governorate": "Y"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_municipality(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/v1/municipalities/", {"name": "X", "governorate": "Y"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)

    def test_citizen_can_submit_proposal_with_author_set(self):
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/proposals/", {
            "municipality": self.municipality.id, "title": "Éclairage rue Bourguiba",
            "description": "Réparer les lampadaires", "estimated_cost": "12000.000",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Proposal.objects.get().author, self.citizen)

    def test_auditor_can_change_proposal_status(self):
        proposal = Proposal.objects.create(
            municipality=self.municipality, author=self.citizen, title="T",
            description="D", estimated_cost="1000.000",
        )
        self.client.force_authenticate(self.auditor)
        r = self.client.post(f"/api/v1/proposals/{proposal.id}/set_status/", {"status": "APPROVED"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, Proposal.Status.APPROVED)

    def test_citizen_cannot_change_proposal_status(self):
        proposal = Proposal.objects.create(
            municipality=self.municipality, author=self.citizen, title="T",
            description="D", estimated_cost="1000.000",
        )
        self.client.force_authenticate(self.citizen)
        r = self.client.post(f"/api/v1/proposals/{proposal.id}/set_status/", {"status": "APPROVED"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_vote_is_rejected(self):
        proposal = Proposal.objects.create(
            municipality=self.municipality, author=self.admin, title="T",
            description="D", estimated_cost="1000.000",
        )
        Vote.objects.create(proposal=proposal, voter=self.citizen)
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/votes/", {"proposal": proposal.id}, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)


class TokenAndExtraTests(APITestCase):
    def setUp(self):
        self.citizen = make_user("c2", Role.COOP_MEMBER)
        self.auditor = make_user("a2", Role.REGIONAL_AUDITOR)
        self.municipality = Municipality.objects.create(name="Sidi Bouzid Nord", governorate="Sidi Bouzid")

    def test_protected_route_refuses_anonymous_user(self):
        r = self.client.get("/api/v1/proposals/")
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_protected_route_refuses_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer jeton-invalide")
        r = self.client.get("/api/v1/proposals/")
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_vote_on_unknown_proposal_is_rejected(self):
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/votes/", {"proposal": 99999}, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_auditor_can_create_project_for_proposal(self):
        proposal = Proposal.objects.create(
            municipality=self.municipality, author=self.citizen, title="Route",
            description="Goudron", estimated_cost="5000.000",
        )
        self.client.force_authenticate(self.auditor)
        r = self.client.post("/api/v1/projects/", {
            "proposal": proposal.id, "budget_allocated": "5000.000", "status": "PLANNED",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)

    def test_citizen_cannot_create_project(self):
        proposal = Proposal.objects.create(
            municipality=self.municipality, author=self.citizen, title="Route",
            description="Goudron", estimated_cost="5000.000",
        )
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/projects/", {
            "proposal": proposal.id, "budget_allocated": "5000.000", "status": "PLANNED",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)


class IntegrationTests(APITestCase):
    def setUp(self):
        self.citizen = make_user("c3", Role.COOP_MEMBER)
        self.other_citizen = make_user("c4", Role.COOP_MEMBER)
        self.auditor = make_user("a3", Role.REGIONAL_AUDITOR)
        self.agent = make_user("agent", Role.AGENT_SERVICE)
        self.municipality = Municipality.objects.create(name="Gafsa Sud", governorate="Gafsa")
        self.other_municipality = Municipality.objects.create(name="Tozeur", governorate="Tozeur")

    def test_citizen_cannot_self_approve_on_create(self):
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/proposals/", {
            "municipality": self.municipality.id, "title": "T", "description": "D",
            "estimated_cost": "1000.000", "status": "APPROVED",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["status"], "SUBMITTED")

    def test_invalid_category_is_rejected(self):
        self.client.force_authenticate(self.citizen)
        r = self.client.post("/api/v1/proposals/", {
            "municipality": self.municipality.id, "title": "T", "description": "D",
            "estimated_cost": "1000.000", "category": "PARKS",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_proposal_filter_by_municipality(self):
        Proposal.objects.create(municipality=self.municipality, author=self.citizen, title="A",
                                description="D", estimated_cost="1.000")
        Proposal.objects.create(municipality=self.other_municipality, author=self.citizen, title="B",
                                description="D", estimated_cost="1.000")
        self.client.force_authenticate(self.citizen)
        r = self.client.get(f"/api/v1/proposals/?municipality={self.municipality.id}")
        self.assertEqual(len(r.data), 1)
        self.assertEqual(r.data[0]["title"], "A")

    def test_budget_available_amount(self):
        budget = MunicipalBudget.objects.create(
            municipality=self.municipality, fiscal_year=2026, total_envelope="10000.000",
        )
        proposal = Proposal.objects.create(municipality=self.municipality, author=self.citizen, title="P",
                                           description="D", estimated_cost="4000.000")
        PublicWorkProject.objects.create(proposal=proposal, budget=budget, budget_allocated="4000.000")
        self.client.force_authenticate(self.citizen)
        r = self.client.get(f"/api/v1/budgets/{budget.id}/")
        self.assertEqual(Decimal(r.data["available_amount"]), Decimal("6000.000"))

    def test_project_over_available_budget_is_rejected(self):
        budget = MunicipalBudget.objects.create(
            municipality=self.municipality, fiscal_year=2026, total_envelope="10000.000",
        )
        proposal = Proposal.objects.create(municipality=self.municipality, author=self.citizen, title="P",
                                           description="D", estimated_cost="7000.000")
        self.client.force_authenticate(self.auditor)
        r = self.client.post("/api/v1/projects/", {
            "proposal": proposal.id, "budget": budget.id, "budget_allocated": "7000.000",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        proposal2 = Proposal.objects.create(municipality=self.municipality, author=self.citizen, title="Q",
                                            description="D", estimated_cost="5000.000")
        r = self.client.post("/api/v1/projects/", {
            "proposal": proposal2.id, "budget": budget.id, "budget_allocated": "5000.000",
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_citizen_cannot_edit_contribution(self):
        proposal = Proposal.objects.create(municipality=self.municipality, author=self.citizen, title="P",
                                           description="D", estimated_cost="1000.000")
        contribution = Contribution.objects.create(proposal=proposal, contributor=self.citizen, amount="50.000")
        self.client.force_authenticate(self.other_citizen)
        r = self.client.patch(f"/api/v1/contributions/{contribution.id}/", {"amount": "1.000"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

    def test_agent_saves_result_and_auditor_decides(self):
        self.client.force_authenticate(self.agent)
        r = self.client.post("/api/v1/agent-results/", {
            "thread_id": "thread-1", "parsed_proposal": {"category": "ROADS"},
        }, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["human_decision"], "PENDING")
        result_id = r.data["id"]

        self.client.force_authenticate(self.auditor)
        r = self.client.post(f"/api/v1/agent-results/{result_id}/decide/",
                             {"human_decision": "APPROVED"}, format="json")
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        result = AgentWorkflowResult.objects.get(thread_id="thread-1")
        self.assertEqual(result.human_decision, "APPROVED")
        self.assertEqual(result.decided_by, self.auditor)

    def test_citizen_cannot_read_agent_results(self):
        self.client.force_authenticate(self.citizen)
        r = self.client.get("/api/v1/agent-results/")
        self.assertEqual(r.status_code, status.HTTP_403_FORBIDDEN)

# Baladiya-Trust - Technical responsibilities: Gmati Chaim
