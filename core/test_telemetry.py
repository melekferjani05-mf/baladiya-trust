from concurrent import futures
from contextlib import contextmanager
from unittest.mock import patch

import grpc

from django.test import TransactionTestCase
from core.models import ChantierTelemetryReading


class TelemetryPersistenceTests(TransactionTestCase):

    def setUp(self):
        from grpc_service import baladiya_server
        from agent.grpc_telemetry_client import (
            baladiya_pb2,
            baladiya_pb2_grpc
        )
        from core import models

        self.server_module = baladiya_server
        self.pb2 = baladiya_pb2
        self.pb2_grpc = baladiya_pb2_grpc

        patcher = patch.object(
            baladiya_server,
            "DJANGO_MODELS",
            models
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    @contextmanager
    def running_server(self):

        server = grpc.server(
            futures.ThreadPoolExecutor(max_workers=2)
        )

        self.pb2_grpc.add_ChantierTelemetryServiceServicer_to_server(
            self.server_module.ChantierTelemetryServicer(),
            server
        )

        port = server.add_insecure_port("127.0.0.1:0")
        self.assertGreater(port, 0)

        server.start()

        try:
            yield f"127.0.0.1:{port}"
        finally:
            server.stop(0).wait()

    def test_persistence_after_server_restart(self):

        from agent.baladiya_grpc_demo import send_demo_telemetry
        from agent.grpc_telemetry_client import evaluate_chantier

        with self.running_server() as target:
            code, ack = send_demo_telemetry(target)

            self.assertEqual(ack.accepted_count, 1)

        reading = ChantierTelemetryReading.objects.get(
            chantier_code=code
        )

        self.assertTrue(reading.is_anomaly)
        self.assertEqual(reading.anomaly_type, "RETARD_TRANCHE")
        self.assertEqual(reading.severity, "CRITICAL")
        self.assertEqual(
            reading.data_source,
            "SIMULATED_TELEMETRY"
        )

        with self.running_server() as target:
            with patch.dict("os.environ", {"GRPC_TARGET": target}):
                result = evaluate_chantier(code)

        self.assertTrue(result["is_anomaly"])
        self.assertEqual(result["anomaly_type"], "RETARD_TRANCHE")
        self.assertAlmostEqual(
            result["anomaly_score"],
            reading.evaluation["anomaly_score"]
        )

        self.assertEqual(
            ChantierTelemetryReading.objects.count(), 1
        )

    def test_invalid_signature_not_persisted(self):

        packet = self.pb2.ChantierPacket(
            chantier_code="TUN-ECL-001",
            governorate="Tunis",
            signature_hmac="INVALID"
        )

        with self.running_server() as target:
            with grpc.insecure_channel(target) as channel:
                stub = (
                    self.pb2_grpc.ChantierTelemetryServiceStub(channel)
                )

                ack = stub.StreamTelemetry(
                    iter([packet]), timeout=10
                )

        self.assertEqual(ack.accepted_count, 0)
        self.assertEqual(ack.rejected_count, 1)
        self.assertEqual(
            ChantierTelemetryReading.objects.count(), 0
        )

    def test_unknown_chantier_returns_not_found(self):

        with self.running_server() as target:
            with grpc.insecure_channel(target) as channel:
                stub = (
                    self.pb2_grpc.ChantierTelemetryServiceStub(channel)
                )

                with self.assertRaises(grpc.RpcError) as error:
                    stub.EvaluateChantier(
                        self.pb2.ChantierRequest(
                            chantier_code="UNKNOWN"
                        ),
                        timeout=10
                    )

        self.assertEqual(
            error.exception.code(),
            grpc.StatusCode.NOT_FOUND
        )

    def test_database_failure_blocks_ingestion(self):

        from agent.baladiya_grpc_demo import send_demo_telemetry

        with self.running_server() as target:

            with patch.object(
                self.server_module,
                "save_to_django",
                side_effect=RuntimeError("Database unavailable")
            ):

                with self.assertRaises(grpc.RpcError) as error:
                    send_demo_telemetry(target)

        self.assertEqual(
            error.exception.code(),
            grpc.StatusCode.INTERNAL
        )

        self.assertEqual(
            ChantierTelemetryReading.objects.count(), 0
        )

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen
