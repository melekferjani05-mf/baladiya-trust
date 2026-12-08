import asyncio
from datetime import datetime, timezone
from pprint import pprint

import grpc

from agent.grpc_telemetry_client import (
    baladiya_pb2,
    baladiya_pb2_grpc
)
from agent.baladiya_agent import build_baladiya_agent
from simulator.baladiya_simulator import (
    build_chantiers,
    sign_packet
)


def send_demo_telemetry(target="localhost:50051"):

    chantier = next(
        ch for ch in build_chantiers().values()
        if ch.governorate == "Tunis"
        and ch.work_type == "ECL"
    )

    timestamp = datetime.now(timezone.utc).isoformat()

    packet = baladiya_pb2.ChantierPacket(
        chantier_code=chantier.code,
        governorate=chantier.governorate,
        latitude=chantier.site_lat,
        longitude=chantier.site_lon,
        avancement_pct=20,
        budget_verse_pct=60,
        depense_jour_tnd=3000,
        iso_timestamp=timestamp,
        signature_hmac=sign_packet(
            chantier.code, 20, 60, 3000, timestamp
        )
    )

    with grpc.insecure_channel(target) as channel:
        stub = baladiya_pb2_grpc.ChantierTelemetryServiceStub(
            channel
        )

        ack = stub.StreamTelemetry(
            iter([packet]), timeout=30
        )

    assert ack.accepted_count == 1
    assert ack.rejected_count == 0
    assert ack.anomaly_triggered

    return chantier.code, ack


async def main():

    code, ack = send_demo_telemetry()

    print("\n===== GRPC STREAM ACK =====")
    print(ack)

    agent = build_baladiya_agent()

    initial_state = {
        "thread_id": "baladiya-grpc-demo-001",
        "municipality": "Tunis",
        "darja_input": "Dhaw fel kayes ma yekhdemch",
        "quantity": 10,
        "project_id": code,
        "contributions": [1000, 1000, 1000],
        "location": "Tunis",
        "existing_proposals": [],
        "correction_attempts": 0,
        "telemetry": {
            "evaluation_mode": "GRPC",
            "chantier_code": code
        }
    }

    config = {
        "configurable": {
            "thread_id": "baladiya-grpc-demo-001"
        }
    }

    result = await asyncio.wait_for(
        agent.ainvoke(initial_state, config=config),
        timeout=120
    )

    print("\n===== GRPC ANOMALY REPORT =====")
    pprint(result.get("anomaly_report"))

    print("\n===== EXECUTION TRACE =====")
    pprint(result.get("skills_trace"))

    print("\n===== FINAL STATUS =====")
    print(result.get("status"))

    print("\n===== FINAL EXPLANATION =====")
    print(result.get("final_explanation"))

    report = result.get("anomaly_report", {})

    assert report.get("data_source") == "GRPC_TELEMETRY"
    assert report.get("is_anomaly") is True
    assert result.get("status") == "REQUIRES_REVIEW"

    print("\nEND-TO-END GRPC INTEGRATION SUCCESSFUL")


if __name__ == "__main__":
    asyncio.run(main())

# Baladiya-Trust - Technical responsibilities: Houmli Rawen, Melek Ferjani
