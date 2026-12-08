import os
from types import SimpleNamespace
from datetime import datetime, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from core.n8n_client import (
    send_n8n_event,
    notify_critical_anomaly,
    notify_blockchain_receipt
)


class N8NTests(SimpleTestCase):

    @patch("core.n8n_client.requests.post")
    def test_authenticated_webhook(self, post):

        post.return_value.status_code = 200

        with patch.dict(os.environ, {
            "BALADIYA_N8N_SECRET": "test-secret",
            "BALADIYA_N8N_WEBHOOK_URL":
                "http://localhost:5678/webhook/baladiya-alert"
        }):

            status = send_n8n_event({"event_type": "TEST"})

        self.assertEqual(status, 200)

        self.assertEqual(
            post.call_args.kwargs["headers"]["X-Baladiya-Secret"],
            "test-secret"
        )

        self.assertFalse(
            post.call_args.kwargs["allow_redirects"]
        )

    @patch("core.n8n_client.requests.post")
    def test_missing_secret_rejected(self, post):

        with patch.dict(os.environ, {
            "BALADIYA_N8N_SECRET": ""
        }):

            with self.assertRaises(RuntimeError):
                send_n8n_event({})

        post.assert_not_called()

    @patch("core.n8n_client.requests.post")
    def test_webhook_error(self, post):

        post.return_value.status_code = 403

        with patch.dict(os.environ, {
            "BALADIYA_N8N_SECRET": "test-secret"
        }):

            with self.assertRaises(RuntimeError):
                send_n8n_event({})

    @patch("core.n8n_client.send_n8n_event")
    def test_normal_reading_ignored(self, send):

        reading = SimpleNamespace(
            is_anomaly=False,
            severity="INFO"
        )

        self.assertIsNone(
            notify_critical_anomaly(reading)
        )

        send.assert_not_called()

    @patch("core.n8n_client.send_n8n_event")
    def test_noncritical_anomaly_ignored(self, send):

        reading = SimpleNamespace(
            is_anomaly=True,
            severity="WARNING"
        )

        self.assertIsNone(
            notify_critical_anomaly(reading)
        )

        send.assert_not_called()

    @patch("core.n8n_client.send_n8n_event")
    def test_critical_anomaly_notification(self, send):

        send.return_value = 200

        reading = SimpleNamespace(
            pk=1,
            is_anomaly=True,
            severity="CRITICAL",
            chantier_code="KAS-ECL-005",
            governorate="Kasserine",
            anomaly_type="RETARD_TRANCHE",
            received_at=datetime.now(timezone.utc),
            data_source="SIMULATED_TELEMETRY"
        )

        self.assertEqual(
            notify_critical_anomaly(reading), 200
        )

        payload = send.call_args.args[0]

        self.assertEqual(
            payload["event_type"], "CRITICAL_ANOMALY"
        )

        self.assertEqual(
            payload["severity"], "CRITICAL"
        )

    @patch("core.n8n_client.send_n8n_event")
    def test_unverified_receipt_ignored(self, send):

        result = SimpleNamespace(
            tx_hash="0x123",
            zk_receipt={"verified": False}
        )

        self.assertIsNone(
            notify_blockchain_receipt(result)
        )

        send.assert_not_called()

    @patch("core.n8n_client.send_n8n_event")
    def test_verified_blockchain_notification(self, send):

        send.return_value = 200

        result = SimpleNamespace(
            tx_hash="0x123",
            zk_receipt={
                "verified": True,
                "mode": "ON_CHAIN_ANVIL",
                "tx_hash": "0x123",
                "test_network_only": True,
                "funds_released": False,
                "agent_thread_id": "test-thread",
                "block_number": 2,
                "zk_commitment_hash": "0x456",
                "public_inputs": {
                    "allocated_units": 1500
                }
            }
        )

        self.assertEqual(
            notify_blockchain_receipt(result), 200
        )

        payload = send.call_args.args[0]

        self.assertEqual(
            payload["event_type"], "BLOCKCHAIN_ANCHORED"
        )

        self.assertEqual(
            payload["allocated_amount"], "1500"
        )

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
