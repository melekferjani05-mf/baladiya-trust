import hashlib
from dataclasses import dataclass
from contracts.web3_zk_client import BaladiyaWeb3ZKClient


@dataclass
class DarjaDialectExtractionSkill:
    '''Skill 1: Normalizes Tunisian Darja municipal requests into structured metrics.'''
    skill_name: str = "DarjaDialectExtractionSkill"

    def execute(self, darja_text: str, governorate: str) -> dict:
        text_lower = darja_text.lower()
        priority = "HIGH" if any(k in text_lower for k in ["urgent", "ma9tou3", "khatar", "7ofra"]) else "NORMAL"
        return {
            "governorate": governorate,
            "normalized_intent": "MUNICIPAL_PUBLIC_WORKS_ALLOCATION",
            "priority": priority,
            "raw_darja": darja_text,
        }


@dataclass
class NationalSovereigntyComplianceSkill:
    '''Skill 2: Verifies Tunisian municipal budget caps and INPDP data residency rules.'''
    skill_name: str = "NationalSovereigntyComplianceSkill"

    def execute(self, approved_units: float, max_quota: float, data_region: str = "TN-SOUSSE-01") -> dict:
        within_budget = approved_units <= max_quota
        sovereign_region = data_region.startswith("TN-")
        return {
            "compliant": bool(within_budget and sovereign_region),
            "within_budget": within_budget,
            "sovereign_region": sovereign_region,
            "approved_units": approved_units,
            "max_quota": max_quota,
        }


class ZKSoulboundResidencyVoterSkill:
    '''
    Skill Étudiant 4 : Vérifie l'éligibilité citoyenne via jeton Soulbound (SBT)
    et génère un nullifier Zero-Knowledge anti-double vote pour Baladiya-Trust.
    '''
    skill_name: str = "ZKSoulboundResidencyVoterSkill"

    def __init__(self, rpc_url: str = None):
        self.client = BaladiyaWeb3ZKClient(rpc_url=rpc_url)

    def execute(
        self,
        citizen_id: str,
        municipality: str,
        proposal_id: str,
        residency_verified: bool = True,
    ) -> dict:
        if self.client.w3 and self.client.w3.is_connected() and self.client.contract is None:
            self.client.compile_and_deploy()

        return self.client.verify_voter_residency(
            citizen_id=citizen_id,
            municipality=municipality,
            proposal_id=proposal_id,
            residency_verified=residency_verified,
        )


class ZKContractSettlementSkill:
    '''Skill 3 (Étudiant 4): Generates a privacy-preserving ZK salted commitment hash and anchors it on-chain.'''
    skill_name: str = "ZKContractSettlementSkill"

    def __init__(self, rpc_url: str = None):
        self.client = BaladiyaWeb3ZKClient(rpc_url=rpc_url)

    def execute(
        self,
        node_code: str,
        approved_units: float,
        max_quota: float,
        governorate: str = "Kasserine",
        thread_id: str = "ds2-baladiya-default",
    ) -> dict:
        if self.client.w3 and self.client.w3.is_connected() and self.client.contract is None:
            self.client.compile_and_deploy()

        return self.client.anchor_settlement_on_chain(
            governorate=governorate,
            agent_thread_id=thread_id,
            node_code=node_code,
            allocated_units=int(approved_units),
            max_quota_units=int(max_quota),
        )

# Baladiya-Trust - Technical responsibilities: Melek Ferjani, Jebari Mootassem
