from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from core.models import Municipality, MunicipalBudget


class GraphQLTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.kasserine = Municipality.objects.create(
            name="Kasserine",
            governorate="Kasserine"
        )

        Municipality.objects.create(
            name="Tunis",
            governorate="Tunis"
        )

        MunicipalBudget.objects.create(
            municipality=self.kasserine,
            fiscal_year=2026,
            total_envelope=50000
        )

        self.auditor = User.objects.create_user(
            username="graphql_auditor",
            role="REGIONAL_AUDITOR",
            governorate="Kasserine"
        )

        self.admin = User.objects.create_user(
            username="graphql_admin",
            role="NATIONAL_ADMIN"
        )

        self.citizen = User.objects.create_user(
            username="graphql_citizen",
            role="COOP_MEMBER"
        )

        self.client = APIClient()

    def execute(self, query, user=None):
        self.client.credentials()

        if user is not None:
            token = str(AccessToken.for_user(user))
            self.client.credentials(
                HTTP_AUTHORIZATION=f"Bearer {token}"
            )

        return self.client.post(
            "/graphql/",
            {"query": query},
            format="json"
        )

    def test_unauthenticated_access(self):
        response = self.execute("{ municipalities { name } }")
        self.assertEqual(response.status_code, 401)

    def test_citizen_access_denied(self):
        response = self.execute(
            "{ municipalities { name } }",
            self.citizen
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_access_all_governorates(self):
        response = self.execute(
            "{ municipalities { name } }",
            self.admin
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("errors", response.data)

        names = {
            item["name"]
            for item in response.data["data"]["municipalities"]
        }

        self.assertEqual(names, {"Kasserine", "Tunis"})

    def test_auditor_governorate_scope(self):
        response = self.execute(
            "{ municipalities { name } }",
            self.auditor
        )

        self.assertNotIn("errors", response.data)

        self.assertEqual(
            response.data["data"]["municipalities"],
            [{"name": "Kasserine"}]
        )

    def test_auditor_other_governorate_denied(self):
        response = self.execute(
            '{ municipality(name: "Tunis") { name } }',
            self.auditor
        )

        self.assertNotIn("errors", response.data)
        self.assertIsNone(
            response.data["data"]["municipality"]
        )

    def test_real_budget_data(self):
        response = self.execute(
            """
            {
              municipality(name: "Kasserine") {
                budgets {
                  fiscalYear
                  totalEnvelope
                  availableAmount
                }
              }
            }
            """,
            self.admin
        )

        self.assertNotIn("errors", response.data)

        budget = response.data["data"]["municipality"]["budgets"][0]

        self.assertEqual(budget["fiscalYear"], 2026)
        self.assertEqual(budget["totalEnvelope"], 50000)
        self.assertEqual(budget["availableAmount"], 50000)

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
