from concurrent import futures

import grpc
import pytest

from agent.grpc_telemetry_client import baladiya_pb2_grpc
from agent.baladiya_grpc_demo import send_demo_telemetry
from grpc_service import baladiya_server
from mcp_server import baladiya_mcp


@pytest.fixture
def grpc_target(monkeypatch):

    monkeypatch.setattr(
        baladiya_server,
        "save_to_django",
        lambda *args: None
    )

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=2)
    )

    baladiya_pb2_grpc.add_ChantierTelemetryServiceServicer_to_server(
        baladiya_server.ChantierTelemetryServicer(),
        server
    )

    port = server.add_insecure_port("127.0.0.1:0")
    assert port > 0

    server.start()

    target = f"127.0.0.1:{port}"

    monkeypatch.setenv("GRPC_TARGET", target)

    try:
        yield target
    finally:
        server.stop(0).wait()


def test_real_grpc_anomaly_detection(grpc_target):

    code, ack = send_demo_telemetry(grpc_target)

    result = baladiya_mcp.detect_project_anomaly({
        "evaluation_mode": "GRPC",
        "chantier_code": code
    })

    assert ack.accepted_count == 1
    assert result["chantier_code"] == code
    assert result["data_source"] == "GRPC_TELEMETRY"
    assert result["is_anomaly"] is True
    assert result["anomaly_type"] == "RETARD_TRANCHE"
    assert result["severity"] == "CRITICAL"


def test_unknown_chantier_no_silent_fallback(
    grpc_target, monkeypatch
):

    def forbidden_fallback(*args):
        pytest.fail("Direct ML fallback must not occur")

    monkeypatch.setattr(
        baladiya_mcp,
        "detect_anomaly",
        forbidden_fallback
    )

    with pytest.raises(RuntimeError, match="NOT_FOUND"):
        baladiya_mcp.detect_project_anomaly({
            "evaluation_mode": "GRPC",
            "chantier_code": "UNKNOWN-CHANTIER"
        })


def test_grpc_requires_chantier_code():

    with pytest.raises(ValueError):
        baladiya_mcp.detect_project_anomaly({
            "evaluation_mode": "GRPC"
        })


def test_invalid_evaluation_mode():

    with pytest.raises(ValueError):
        baladiya_mcp.detect_project_anomaly({
            "evaluation_mode": "INVALID"
        })


def test_grpc_rejects_unexpected_telemetry():

    with pytest.raises(ValueError):
        baladiya_mcp.detect_project_anomaly({
            "evaluation_mode": "GRPC",
            "chantier_code": "TUN-ECL-001",
            "budget_verse_pct": 60
        })

# Baladiya-Trust - Technical responsibilities: Houmli Rawen, Melek Ferjani
