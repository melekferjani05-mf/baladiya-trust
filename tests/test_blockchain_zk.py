import unittest
from contracts.web3_zk_client import BaladiyaWeb3ZKClient
from agent.skills.tunisovereign_skills import ZKSoulboundResidencyVoterSkill


class TestBaladiyaBlockchainZK(unittest.TestCase):
    """Suite de tests Étudiant 4 : Smart Contract, ZK Prover & ZKSoulboundResidencyVoterSkill."""

    def setUp(self):
        self.client = BaladiyaWeb3ZKClient()
        if self.client.w3 and self.client.w3.is_connected():
            self.client.compile_and_deploy()

    def test_01_valid_citizen_vote_and_anti_double_vote(self):
        """Vérifie l'éligibilité d'un citoyen et le blocage d'un second vote sur le même projet."""
        res = self.client.verify_voter_residency(
            citizen_id="CIN-11223344",
            municipality="Kasserine",
            proposal_id="PROJ-EAU-01",
            residency_verified=True,
        )
        self.assertTrue(res["eligible"])
        self.assertTrue(res["voter_nullifier"].startswith("0x"))

        with self.assertRaises(Exception):
            self.client.verify_voter_residency(
                citizen_id="CIN-11223344",
                municipality="Kasserine",
                proposal_id="PROJ-EAU-01",
                residency_verified=True,
            )

    def test_02_ineligible_citizen_rejected(self):
        """Rejette un citoyen n'ayant pas de preuve de résidence valide."""
        with self.assertRaises(PermissionError):
            self.client.verify_voter_residency(
                citizen_id="CIN-99999999",
                municipality="Tunis",
                proposal_id="PROJ-EAU-01",
                residency_verified=False,
            )

    def test_03_budget_quota_enforcement(self):
        """Bloque le déblocage financier si le montant dépasse le plafond voté."""
        with self.assertRaises(ValueError):
            self.client.anchor_settlement_on_chain(
                governorate="Kasserine",
                agent_thread_id="thread-overbudget",
                node_code="BAL-KASS-02",
                allocated_units=65000,
                max_quota_units=50000,
            )

    def test_04_valid_settlement_and_anti_double_spending(self):
        """Valide le paiement ZK, l'enregistrement du tx_hash, l'audit et bloque le double versement."""
        fixed_salt = "a1b2c3d4e5f60718293a4b5c6d7e8f90"
        receipt = self.client.anchor_settlement_on_chain(
            governorate="Kasserine",
            agent_thread_id="thread-valid-01",
            node_code="BAL-KASS-03",
            allocated_units=40000,
            max_quota_units=50000,
            salt_hex=fixed_salt,
        )
        self.assertTrue(receipt["tx_hash"].startswith("0x"))

        audit = self.client.verify_transaction_on_chain(
            tx_hash=receipt["tx_hash"],
            zk_commitment_hash=receipt["zk_commitment_hash"],
        )
        self.assertTrue(audit["verified"])

        with self.assertRaises(Exception):
            self.client.anchor_settlement_on_chain(
                governorate="Kasserine",
                agent_thread_id="thread-valid-01",
                node_code="BAL-KASS-03",
                allocated_units=40000,
                max_quota_units=50000,
                salt_hex=fixed_salt,
            )

    def test_05_soulbound_voter_skill_execution(self):
        """Teste directement le Skill ZKSoulboundResidencyVoterSkill."""
        skill = ZKSoulboundResidencyVoterSkill()
        out = skill.execute(
            citizen_id="CIN-55667788",
            municipality="Sfax",
            proposal_id="PROJ-SOLAR-04",
            residency_verified=True,
        )
        self.assertTrue(out["eligible"])
        self.assertEqual(out["municipality"], "Sfax")


if __name__ == "__main__":
    unittest.main(verbosity=2)

# Baladiya-Trust - Technical responsibilities: Jebari Mootassem
