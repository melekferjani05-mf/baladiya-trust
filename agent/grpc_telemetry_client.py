import os
import sys
from pathlib import Path

import grpc

GRPC_DIR = Path(__file__).resolve().parents[1] / "grpc_service"

if str(GRPC_DIR) not in sys.path:
    sys.path.insert(0, str(GRPC_DIR))

import baladiya_pb2
import baladiya_pb2_grpc


def evaluate_chantier(chantier_code: str) -> dict:
    """Retrieve the latest project evaluation from the gRPC server."""

    if not isinstance(chantier_code, str) or not chantier_code.strip():
        raise ValueError("chantier_code is required")

    chantier_code = chantier_code.strip()
    target = os.getenv("GRPC_TARGET", "localhost:50051")

    try:
        with grpc.insecure_channel(target) as channel:
            stub = baladiya_pb2_grpc.ChantierTelemetryServiceStub(channel)

            response = stub.EvaluateChantier(
                baladiya_pb2.ChantierRequest(
                    chantier_code=chantier_code
                ),
                timeout=10
            )

    except grpc.RpcError as exc:
        raise RuntimeError(
            f"gRPC evaluation failed: {exc.code().name}"
        ) from exc

    if response.chantier_code != chantier_code:
        raise RuntimeError("Unexpected chantier identifier")

    if response.status not in {"NORMAL", "ANOMALIE"}:
        raise RuntimeError("Unknown gRPC evaluation status")

    return {
        "chantier_code": response.chantier_code,
        "status": response.status,
        "is_anomaly": response.status == "ANOMALIE",
        "anomaly_type": response.anomaly_type,
        "severity": response.severity,
        "anomaly_score": response.anomaly_score,
        "avancement_prevu_7j": response.avancement_prevu_7j,
        "data_source": "GRPC_TELEMETRY",
        "evaluation_scope": "LATEST_RECEIVED_READING"
    }

# Baladiya-Trust - Technical responsibilities: Houmli Rawen, Melek Ferjani
