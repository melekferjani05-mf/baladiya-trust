import os
import re
from decimal import Decimal
from pathlib import Path



def normalize_governorate(value):
    import unicodedata

    if not isinstance(value, str):
        raise ValueError("Invalid governorate")

    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    value = " ".join(value.casefold().split())

    prefix = "municipalite de "

    if value.startswith(prefix):
        value = value[len(prefix):].strip()

    if not value:
        raise ValueError("Empty governorate")

    return value


def verify_settlement_receipt(result, tx_hash):
    from web3 import Web3
    from solcx import compile_source

    if not isinstance(tx_hash, str) or not re.fullmatch(
        r"0x[0-9a-fA-F]{64}", tx_hash
    ):
        raise ValueError("Invalid transaction hash")

    if result.human_decision != "APPROVED":
        raise ValueError("Human approval required")

    if not result.decided_by_id or not result.decided_at:
        raise ValueError("Authenticated reviewer required")

    if result.policy_report.get("compliant") is not True:
        raise ValueError("Policy validation required")

    if result.funding_result.get("data_source") != "DJANGO_REST_API":
        raise ValueError("Django funding data required")

    if result.anomaly_report.get("is_anomaly") is True:
        raise ValueError("Construction anomaly detected")

    project = result.funding_result["projects"][
        str(result.proposal_id)
    ]

    amount = Decimal(str(project["approved_matching"]))
    quota = Decimal(str(result.policy_report["available_budget"]))

    if not amount.is_finite() or not quota.is_finite():
        raise ValueError("Invalid financial values")

    if amount <= 0 or amount > quota:
        raise ValueError("Invalid settlement amount")

    if amount != int(amount) or quota != int(quota):
        raise ValueError("Fractional units unsupported")

    rpc_url = os.getenv(
        "WEB3_RPC_URL", "http://127.0.0.1:8545"
    )

    if rpc_url not in (
        "http://127.0.0.1:8545",
        "http://localhost:8545",
        "http://anvil-blockchain:8545"
    ):
        raise ValueError("Local test blockchain required")

    w3 = Web3(Web3.HTTPProvider(rpc_url))

    if not w3.is_connected() or w3.eth.chain_id != 31337:
        raise ConnectionError("Anvil unavailable")

    address = w3.to_checksum_address(
        os.environ["CONTRACT_ADDRESS"]
    )

    if not w3.eth.get_code(address):
        raise ValueError("Contract unavailable")

    receipt = w3.eth.get_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise ValueError("Transaction failed")

    if w3.to_checksum_address(receipt.to) != address:
        raise ValueError("Unexpected contract address")

    source = (
        Path(__file__).resolve().parents[1]
        / "contracts"
        / "TuniSovereignLedger.sol"
    ).read_text(encoding="utf-8")

    compiled = compile_source(
        source,
        output_values=["abi"],
        solc_version="0.8.20"
    )

    contract = w3.eth.contract(
        address=address,
        abi=compiled["<stdin>:TuniSovereignLedger"]["abi"]
    )

    events = (
        contract.events.ZKSettlementAnchored()
        .process_receipt(receipt)
    )

    if len(events) != 1:
        raise ValueError("Expected one settlement event")

    event = events[0]["args"]
    municipality = result.parsed_proposal["municipality"]

    if (
        event["agentThreadId"] != result.thread_id
        or normalize_governorate(event["governorate"]) != normalize_governorate(municipality)
        or event["allocatedUnits"] != int(amount)
        or event["maxQuotaUnits"] != int(quota)
    ):
        raise ValueError("Settlement data mismatch")

    commitment = event["zkCommitmentHash"]

    stored = contract.functions.settlements(
        commitment
    ).call()

    if (
        stored[1] != event["governorate"]
        or stored[2] != result.thread_id
        or stored[3] != int(amount)
        or stored[4] != int(quota)
        or stored[5] <= 0
        or stored[6] is not True
    ):
        raise ValueError("Settlement not verified")

    return {
        "mode": "ON_CHAIN_ANVIL",
        "tx_hash": tx_hash.lower(),
        "zk_commitment_hash": "0x" + bytes(commitment).hex(),
        "contract_address": address,
        "block_number": receipt.blockNumber,
        "agent_thread_id": result.thread_id,
        "governorate": event["governorate"],
        "public_inputs": {
            "allocated_units": int(amount),
            "max_quota_units": int(quota),
            "compliance_valid": True
        },
        "verified": True,
        "test_network_only": True,
        "funds_released": False
    }

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Jebari Mootassem
