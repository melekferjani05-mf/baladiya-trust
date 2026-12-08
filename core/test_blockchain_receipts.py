from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import AgentWorkflowResult


class BlockchainReceiptTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.agent = User.objects.create_user(
            username="settlement_agent",
            password="TestPassword123!",
            role="AGENT_SERVICE"
        )

        self.auditor = User.objects.create_user(
            username="settlement_auditor",
            password="TestPassword123!",
            role="REGIONAL_AUDITOR"
        )

        self.result = AgentWorkflowResult.objects.create(
            thread_id="blockchain-test",
            human_decision="APPROVED"
        )

        self.client = APIClient()

        self.client.force_authenticate(user=self.agent)

        self.url = (
            f"/api/v1/agent-results/{self.result.pk}/settlement/"
        )

        self.tx_hash = "0x" + "ab" * 32

        self.receipt = {
            "tx_hash": self.tx_hash,
            "mode": "ON_CHAIN_ANVIL",
            "verified": True,
            "test_network_only": True,
            "funds_released": False
        }

    def test_auditor_cannot_save_receipt(self):
        self.client.force_authenticate(user=self.auditor)

        response = self.client.post(
            self.url,
            {"tx_hash": self.tx_hash},
            format="json"
        )

        self.assertEqual(response.status_code, 403)

    def test_pending_approval_rejected(self):
        self.result.human_decision = "PENDING"
        self.result.save()

        response = self.client.post(
            self.url,
            {"tx_hash": self.tx_hash},
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    @patch("core.blockchain_receipts.verify_settlement_receipt")
    def test_verified_receipt_saved(self, verify):
        verify.return_value = self.receipt

        response = self.client.post(
            self.url,
            {"tx_hash": self.tx_hash},
            format="json"
        )

        self.assertEqual(response.status_code, 200)

        self.result.refresh_from_db()

        self.assertEqual(self.result.tx_hash, self.tx_hash)
        self.assertTrue(self.result.zk_receipt["verified"])

    @patch("core.blockchain_receipts.verify_settlement_receipt")
    def test_invalid_receipt_rejected(self, verify):
        verify.side_effect = ValueError("Invalid receipt")

        response = self.client.post(
            self.url,
            {"tx_hash": self.tx_hash},
            format="json"
        )

        self.assertEqual(response.status_code, 400)

        self.result.refresh_from_db()
        self.assertIsNone(self.result.tx_hash)

    @patch("core.blockchain_receipts.verify_settlement_receipt")
    def test_existing_receipt_idempotent(self, verify):
        self.result.tx_hash = self.tx_hash
        self.result.zk_receipt = self.receipt
        self.result.save()

        response = self.client.post(
            self.url,
            {"tx_hash": self.tx_hash},
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        verify.assert_not_called()

    def test_receipt_replacement_rejected(self):
        self.result.tx_hash = self.tx_hash
        self.result.zk_receipt = self.receipt
        self.result.save()

        response = self.client.post(
            self.url,
            {"tx_hash": "0x" + "cd" * 32},
            format="json"
        )

        self.assertEqual(response.status_code, 400)

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Jebari Mootassem
