from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from core.models import ChantierTelemetryReading


class SSETests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.auditor = User.objects.create_user(
            username="sse_auditor",
            role="REGIONAL_AUDITOR",
            governorate="Kasserine"
        )

        self.admin = User.objects.create_user(
            username="sse_admin",
            role="NATIONAL_ADMIN"
        )

        self.citizen = User.objects.create_user(
            username="sse_citizen",
            role="COOP_MEMBER"
        )

        self.kasserine = ChantierTelemetryReading.objects.create(
            chantier_code="KAS-ECL-005",
            governorate="Kasserine",
            packet={"latitude": 35.16, "longitude": 8.83},
            evaluation={},
            is_anomaly=True,
            anomaly_type="RETARD_TRANCHE",
            severity="CRITICAL"
        )

        self.tunis = ChantierTelemetryReading.objects.create(
            chantier_code="TUN-ECL-001",
            governorate="Tunis",
            packet={"latitude": 36.8, "longitude": 10.2},
            evaluation={},
            is_anomaly=False,
            anomaly_type="AUCUNE",
            severity="LOW"
        )

        self.client = APIClient()

    def connect(self, user=None, cursor="0"):

        self.client.credentials()

        if user is not None:
            token = str(AccessToken.for_user(user))

            self.client.credentials(
                HTTP_AUTHORIZATION=f"Bearer {token}"
            )

        return self.client.get(
            f"/events/telemetry/?after_id={cursor}",
            HTTP_ACCEPT="text/event-stream"
        )

    def test_unauthenticated_access(self):
        response = self.connect()
        self.assertEqual(response.status_code, 401)

    def test_citizen_access_denied(self):
        response = self.connect(self.citizen)
        self.assertEqual(response.status_code, 403)

    def test_invalid_cursor(self):
        response = self.connect(self.admin, "-1")
        self.assertEqual(response.status_code, 400)

    @patch("dashboard.sse_server.close_old_connections")
    def test_real_sse_event(self, mocked_close):

        response = self.connect(self.admin)

        try:
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.streaming)
            self.assertIn(
                "text/event-stream",
                response["Content-Type"]
            )

            stream = iter(response.streaming_content)

            connected = next(stream).decode()
            event = next(stream).decode()

            self.assertIn("event: connected", connected)
            self.assertIn("event: telemetry", event)
            self.assertIn("KAS-ECL-005", event)
            self.assertIn("RETARD_TRANCHE", event)

        finally:
            response.close()

    @patch("dashboard.sse_server.close_old_connections")
    def test_auditor_governorate_scope(self, mocked_close):

        response = self.connect(self.auditor)

        try:
            stream = iter(response.streaming_content)

            next(stream)

            event = next(stream).decode()
            heartbeat = next(stream).decode()

            self.assertIn("KAS-ECL-005", event)
            self.assertNotIn("TUN-ECL-001", event)
            self.assertIn(": heartbeat", heartbeat)

        finally:
            response.close()

    @patch("dashboard.sse_server.close_old_connections")
    def test_cursor_recovery(self, mocked_close):

        response = self.connect(
            self.admin,
            str(self.kasserine.pk)
        )

        try:
            stream = iter(response.streaming_content)

            next(stream)

            event = next(stream).decode()

            self.assertIn("TUN-ECL-001", event)
            self.assertNotIn("KAS-ECL-005", event)

        finally:
            response.close()

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
