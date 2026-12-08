import os
import requests


def send_n8n_event(payload):

    secret = os.getenv("BALADIYA_N8N_SECRET")

    if not secret:
        raise RuntimeError(
            "Missing BALADIYA_N8N_SECRET configuration."
        )

    url = os.getenv(
        "BALADIYA_N8N_WEBHOOK_URL",
        "http://127.0.0.1:5678/webhook/baladiya-alert"
    )

    response = requests.post(
        url,
        json=payload,
        headers={
            "X-Baladiya-Secret": secret
        },
        timeout=15,
        allow_redirects=False
    )

    if not 200 <= response.status_code < 300:
        raise RuntimeError(
            f"n8n rejected event: HTTP {response.status_code}"
        )

    return response.status_code


def notify_critical_anomaly(reading):

    if not reading.is_anomaly:
        return None

    if reading.severity != "CRITICAL":
        return None

    payload = {
        "event_id": f"telemetry-{reading.pk}",
        "event_type": "CRITICAL_ANOMALY",
        "chantier_code": reading.chantier_code,
        "governorate": reading.governorate,
        "anomaly_type": reading.anomaly_type,
        "severity": reading.severity,
        "alert_type": "Notification Auditeur",
        "message": (
            f"Alerte critique sur {reading.chantier_code}: "
            f"{reading.anomaly_type}"
        ),
        "timestamp": reading.received_at.isoformat(),
        "source": "Baladiya-Trust",
        "data_source": reading.data_source
    }

    return send_n8n_event(payload)



def notify_blockchain_receipt(result):

    from datetime import datetime, timezone

    receipt = result.zk_receipt or {}

    if not result.tx_hash:
        return None

    if receipt.get("verified") is not True:
        return None

    if receipt.get("mode") != "ON_CHAIN_ANVIL":
        return None

    if receipt.get("tx_hash") != result.tx_hash:
        return None

    if receipt.get("test_network_only") is not True:
        return None

    if receipt.get("funds_released") is not False:
        return None

    payload = {
        "event_type": "BLOCKCHAIN_ANCHORED",
        "event_id": f"blockchain-{result.tx_hash}",
        "severity": "INFO",
        "thread_id": receipt["agent_thread_id"],
        "tx_hash": result.tx_hash,
        "block_number": str(receipt["block_number"]),
        "zk_commitment": receipt["zk_commitment_hash"],
        "allocated_amount": str(
            receipt["public_inputs"]["allocated_units"]
        ),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "Baladiya-Trust"
    }

    return send_n8n_event(payload)

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
