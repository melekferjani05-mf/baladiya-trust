"""
Baladiya-Trust - Client gRPC (Étudiant 2)
Envoie la télémétrie simulée au serveur en client-streaming, puis interroge un chantier en unary.

Lancer (serveur démarré dans un autre terminal) :  python grpc_service/baladiya_client.py
"""
from __future__ import annotations

import os
import sys
import time

import grpc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import baladiya_pb2               # noqa: E402
import baladiya_pb2_grpc          # noqa: E402
from simulator.baladiya_simulator import iter_packets, simulate  # noqa: E402


def packet_generator(df):
    """Transforme chaque relevé simulé en message protobuf ChantierPacket."""
    for p in iter_packets(df):
        yield baladiya_pb2.ChantierPacket(**p)


def main(target: str = "localhost:50051"):
    df = simulate(seed=7)  # jeu différent de celui d'entraînement
    with grpc.insecure_channel(target) as channel:
        stub = baladiya_pb2_grpc.ChantierTelemetryServiceStub(channel)

        # 1) Client-streaming
        t0 = time.perf_counter()
        ack = stub.StreamTelemetry(packet_generator(df))
        dt = time.perf_counter() - t0
        print(f"[StreamTelemetry] {ack.accepted_count} paquets acceptés, "
              f"{ack.rejected_count} rejetés, {ack.anomaly_count} anomalies "
              f"en {dt:.2f} s (CRITICAL : {ack.anomaly_triggered})")
        print(f"  Chantiers signalés : {list(ack.flagged_chantiers)}")
        print(f"  Anomalies réellement injectées : {int(df['is_anomaly'].sum())}")

        # 2) Unary
        code = ack.flagged_chantiers[0] if ack.flagged_chantiers else df["chantier_code"].iloc[0]
        rep = stub.EvaluateChantier(baladiya_pb2.ChantierRequest(chantier_code=code))
        print(f"[EvaluateChantier] {rep.chantier_code} -> {rep.status} | {rep.anomaly_type} | "
              f"{rep.severity} | score={rep.anomaly_score:.3f} | "
              f"avancement prévu +7 j = {rep.avancement_prevu_7j:.1f} %")


if __name__ == "__main__":
    main(os.getenv("GRPC_TARGET", "localhost:50051"))

# Baladiya-Trust - Technical responsibilities: Houmli Rawen
