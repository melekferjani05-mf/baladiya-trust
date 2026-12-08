import asyncio
import os
from decimal import Decimal


def anchor_test_receipt(state):
    from agent.skills.tunisovereign_skills import (
        ZKContractSettlementSkill
    )
    from solcx import compile_source
    from pathlib import Path

    if state["status"] != "HUMAN_APPROVED":
        raise ValueError("Human approval required")

    decision = state["human_decision"]

    if decision.get("approved") is not True:
        raise ValueError("Funding not approved")

    if not decision.get("reviewer_id") or not decision.get("reviewed_at"):
        raise ValueError("Authenticated Django reviewer required")

    if state["policy_report"].get("compliant") is not True:
        raise ValueError("Policy validation required")

    funding = state["funding_result"]

    if funding.get("data_source") != "DJANGO_REST_API":
        raise ValueError("Authenticated Django funding data required")

    if state.get("anomaly_report", {}).get("is_anomaly") is True:
        raise ValueError("Construction anomaly detected")

    project = funding["projects"][state["project_id"]]

    amount = Decimal(str(project["approved_matching"]))
    quota = Decimal(str(state["policy_report"]["available_budget"]))
    total = Decimal(str(project["total_funding"]))
    cost = Decimal(str(state["cost_estimation"]["estimated_cost"]))

    if not all(x.is_finite() for x in (amount, quota, total, cost)):
        raise ValueError("Invalid financial values")

    if amount <= 0 or amount > quota or total > cost:
        raise ValueError("Invalid settlement amount")

    if amount != amount.to_integral_value():
        raise ValueError("Fractional settlement units unsupported")

    if quota != quota.to_integral_value():
        raise ValueError("Fractional quota units unsupported")

    rpc_url = os.getenv(
        "WEB3_RPC_URL",
        "http://127.0.0.1:8545"
    )

    allowed_urls = (
        "http://127.0.0.1:8545",
        "http://localhost:8545",
        "http://anvil-blockchain:8545"
    )

    if rpc_url not in allowed_urls:
        raise ValueError("Only local test blockchain permitted")

    address = os.environ["CONTRACT_ADDRESS"]
    governorate = os.environ["BALADIYA_SETTLEMENT_GOVERNORATE"]

    from core.blockchain_receipts import normalize_governorate

    municipality = state["municipality"]

    parsed = state.get("parsed_proposal", {})

    if parsed and normalize_governorate(
        parsed["municipality"]
    ) != normalize_governorate(municipality):
        raise ValueError("Inconsistent proposal municipality")

    if normalize_governorate(governorate) != normalize_governorate(municipality):
        raise ValueError("Settlement governorate mismatch")

    skill = ZKContractSettlementSkill(rpc_url=rpc_url)
    client = skill.client
    w3 = client.w3

    if w3 is None or not w3.is_connected():
        raise ConnectionError("Anvil is unavailable")

    if w3.eth.chain_id != 31337:
        raise ValueError("Expected local Anvil chain ID 31337")

    address = w3.to_checksum_address(address)

    if not w3.eth.get_code(address):
        raise ValueError("Smart contract not deployed")

    source = Path(
        "contracts/TuniSovereignLedger.sol"
    ).read_text(encoding="utf-8")

    compiled = compile_source(
        source,
        output_values=["abi"],
        solc_version="0.8.20"
    )

    interface = compiled["<stdin>:TuniSovereignLedger"]

    client.contract_address = address
    client.abi = interface["abi"]

    client.contract = w3.eth.contract(
        address=address,
        abi=client.abi
    )

    thread_id = state["thread_id"]

    previous_events = (
        client.contract.events.ZKSettlementAnchored()
        .get_logs(from_block=0, to_block="latest")
    )

    for event in previous_events:
        if event["args"]["agentThreadId"] == thread_id:
            raise ValueError(
                "Settlement already recorded for this thread"
            )

    result = skill.execute(
        node_code=str(state["project_id"]),
        approved_units=int(amount),
        max_quota=int(quota),
        governorate=governorate,
        thread_id=thread_id
    )

    if result.get("mode") != "ON_CHAIN_ANVIL":
        raise RuntimeError("Simulated blockchain receipt rejected")

    receipt = w3.eth.get_transaction_receipt(result["tx_hash"])

    if receipt.status != 1:
        raise RuntimeError("Blockchain transaction failed")

    if w3.to_checksum_address(receipt.to) != address:
        raise RuntimeError("Unexpected settlement contract")

    commitment = w3.to_bytes(
        hexstr=result["zk_commitment_hash"]
    )

    stored = client.contract.functions.settlements(
        commitment
    ).call()

    if (
        stored[1] != governorate
        or stored[2] != thread_id
        or stored[3] != int(amount)
        or stored[4] != int(quota)
        or stored[5] <= 0
        or stored[6] is not True
    ):
        raise RuntimeError("On-chain settlement mismatch")

    result["verified"] = True
    result["contract_address"] = address
    result["test_network_only"] = True
    result["funds_released"] = False

    return result


async def blockchain_settlement_node(state):
    trace = state.get("skills_trace", []) + [
        "ZKContractSettlementSkill"
    ]

    try:
        receipt = await asyncio.to_thread(
            anchor_test_receipt, state
        )

        return {
            "zk_receipt": receipt,
            "skills_trace": trace,
            "status": "BLOCKCHAIN_ANCHORED",
            "final_explanation": (
                state.get("final_explanation", "")
                + " Funding commitment anchored on local Anvil."
                + " No real funds transferred."
            )
        }

    except Exception as exc:
        return {
            "zk_receipt": {
                "verified": False,
                "mode": "SETTLEMENT_FAILED",
                "error_type": type(exc).__name__,
                "funds_released": False
            },
            "skills_trace": trace,
            "status": "REQUIRES_REVIEW",
            "final_explanation": (
                "Blockchain settlement could not be verified. "
                "Manual review required before any retry."
            )
        }


def route_after_human_approval(state):
    if (
        state.get("status") == "HUMAN_APPROVED"
        and state.get("human_decision", {}).get("approved") is True
    ):
        return "settlement"

    return "finish"

# Baladiya-Trust - Technical responsibilities: Jebari Mootassem
