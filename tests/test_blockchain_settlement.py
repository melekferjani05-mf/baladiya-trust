import asyncio
import sys
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock

from agent.baladiya_agent import build_baladiya_agent

from agent.blockchain_settlement import (
    anchor_test_receipt,
    blockchain_settlement_node,
    route_after_human_approval,
)


@pytest.fixture
def state():
    return {
        "status": "HUMAN_APPROVED",
        "thread_id": "settlement-test-001",
        "municipality": "Kasserine",
        "project_id": "P001",
        "skills_trace": [],
        "human_decision": {
            "approved": True,
            "reviewer_id": 5,
            "reviewed_at": "2026-12-07T15:48:51"
        },
        "policy_report": {
            "compliant": True,
            "available_budget": 50000
        },
        "funding_result": {
            "data_source": "DJANGO_REST_API",
            "projects": {
                "P001": {
                    "approved_matching": 1500,
                    "total_funding": 4500
                }
            }
        },
        "cost_estimation": {
            "estimated_cost": 4500
        },
        "anomaly_report": {
            "is_anomaly": False
        }
    }


@pytest.fixture
def blockchain(monkeypatch):

    from agent.skills import tunisovereign_skills

    address = "0x" + "11" * 20

    monkeypatch.setenv(
        "WEB3_RPC_URL",
        "http://127.0.0.1:8545"
    )

    monkeypatch.setenv("CONTRACT_ADDRESS", address)

    monkeypatch.setenv(
        "BALADIYA_SETTLEMENT_GOVERNORATE",
        "Kasserine"
    )

    monkeypatch.setitem(
        sys.modules,
        "solcx",
        SimpleNamespace(
            compile_source=lambda *a, **kw: {
                "<stdin>:TuniSovereignLedger": {"abi": []}
            }
        )
    )

    skill = MagicMock()
    client = skill.client
    w3 = client.w3

    w3.is_connected.return_value = True
    w3.eth.chain_id = 31337
    w3.eth.get_code.return_value = b"contract"
    w3.to_checksum_address.side_effect = lambda x: x
    w3.to_bytes.return_value = b"commitment"

    contract = MagicMock()

    w3.eth.contract.return_value = contract

    contract.events.ZKSettlementAnchored.return_value.get_logs.return_value = []

    contract.functions.settlements.return_value.call.return_value = (
        b"commitment",
        "Kasserine",
        "settlement-test-001",
        1500,
        50000,
        123456,
        True
    )

    w3.eth.get_transaction_receipt.return_value = (
        SimpleNamespace(status=1, to=address)
    )

    skill.execute.return_value = {
        "mode": "ON_CHAIN_ANVIL",
        "tx_hash": "0x" + "22" * 32,
        "zk_commitment_hash": "0x" + "33" * 32
    }

    monkeypatch.setattr(
        tunisovereign_skills,
        "ZKContractSettlementSkill",
        lambda **kwargs: skill
    )

    return skill, w3, contract


def test_optional_graph_node():

    normal = build_baladiya_agent()
    enabled = build_baladiya_agent(enable_settlement=True)

    assert "blockchain_settlement" not in normal.get_graph().nodes

    assert "blockchain_settlement" in enabled.get_graph().nodes


def test_approval_routing(state):

    assert route_after_human_approval(state) == "settlement"

    state["status"] = "HUMAN_REJECTED"

    assert route_after_human_approval(state) == "finish"


@pytest.mark.parametrize("condition", [
    "missing_reviewer",
    "invalid_policy",
    "simulated_data",
    "critical_anomaly"
])
def test_invalid_settlement_blocked(state, blockchain, condition):

    skill, _, _ = blockchain

    if condition == "missing_reviewer":
        state["human_decision"].pop("reviewer_id")

    elif condition == "invalid_policy":
        state["policy_report"]["compliant"] = False

    elif condition == "simulated_data":
        state["funding_result"]["data_source"] = "SIMULATED"

    elif condition == "critical_anomaly":
        state["anomaly_report"]["is_anomaly"] = True

    with pytest.raises(ValueError):
        anchor_test_receipt(state)

    skill.execute.assert_not_called()


def test_verified_receipt(state, blockchain):

    skill, _, _ = blockchain

    result = anchor_test_receipt(state)

    assert result["mode"] == "ON_CHAIN_ANVIL"
    assert result["verified"] is True
    assert result["funds_released"] is False
    assert result["test_network_only"] is True

    skill.execute.assert_called_once_with(
        node_code="P001",
        approved_units=1500,
        max_quota=50000,
        governorate="Kasserine",
        thread_id="settlement-test-001"
    )


def test_simulated_receipt_rejected(state, blockchain):

    skill, _, _ = blockchain

    skill.execute.return_value["mode"] = (
        "LOCAL_ZK_PROVER_VERIFIED"
    )

    with pytest.raises(RuntimeError):
        anchor_test_receipt(state)


def test_failed_transaction_rejected(state, blockchain):

    _, w3, _ = blockchain

    w3.eth.get_transaction_receipt.return_value.status = 0

    with pytest.raises(RuntimeError):
        anchor_test_receipt(state)


def test_anvil_unavailable(state, blockchain):

    skill, w3, _ = blockchain

    w3.is_connected.return_value = False

    with pytest.raises(ConnectionError):
        anchor_test_receipt(state)

    skill.execute.assert_not_called()


def test_duplicate_thread_blocked(state, blockchain):

    skill, _, contract = blockchain

    contract.events.ZKSettlementAnchored.return_value.get_logs.return_value = [
        {
            "args": {
                "agentThreadId": state["thread_id"]
            }
        }
    ]

    with pytest.raises(ValueError):
        anchor_test_receipt(state)

    skill.execute.assert_not_called()


def test_node_requires_review_on_failure(state, blockchain):

    _, w3, _ = blockchain

    w3.is_connected.return_value = False

    result = asyncio.run(
        blockchain_settlement_node(state)
    )

    assert result["status"] == "REQUIRES_REVIEW"
    assert result["zk_receipt"]["verified"] is False
    assert result["zk_receipt"]["funds_released"] is False

# Baladiya-Trust - Technical responsibilities: Jebari Mootassem

def test_governorate_normalization():
    from core.blockchain_receipts import normalize_governorate

    assert normalize_governorate("Kasserine") == normalize_governorate(
        "Municipalit\u00e9 de Kasserine"
    )

    assert normalize_governorate("Kasserine") != normalize_governorate(
        "Sfax"
    )


def test_wrong_governorate_rejected(state, blockchain, monkeypatch):
    monkeypatch.setenv(
        "BALADIYA_SETTLEMENT_GOVERNORATE", "Sfax"
    )

    with pytest.raises(ValueError, match="Settlement governorate mismatch"):
        anchor_test_receipt(state)

    blockchain[0].execute.assert_not_called()


def test_inconsistent_municipality_rejected(state, blockchain):
    state["parsed_proposal"] = {"municipality": "Sfax"}

    with pytest.raises(ValueError, match="Inconsistent proposal municipality"):
        anchor_test_receipt(state)

    blockchain[0].execute.assert_not_called()
