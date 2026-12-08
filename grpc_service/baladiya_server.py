"""
Baladiya-Trust - Serveur gRPC de télémétrie des chantiers (Étudiant 2)

RPC implémentés (voir protos/baladiya.proto) :
  - StreamTelemetry  (client-streaming) : reçoit un flux de paquets, vérifie la signature HMAC,
                                         score chaque paquet avec IsolationForest, renvoie un bilan.
  - EvaluateChantier (unary)            : renvoie l'état du dernier relevé d'un chantier.

Avant de lancer, générer les stubs (depuis la racine du projet) :
  python -m grpc_tools.protoc -I./protos --python_out=./grpc_service --grpc_python_out=./grpc_service ./protos/baladiya.proto

Lancer :  python grpc_service/baladiya_server.py
"""
from __future__ import annotations

import logging
import os
import sys
from concurrent import futures

import grpc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (HERE, ROOT):            # pour importer les stubs générés + simulateur + ML
    if p not in sys.path:
        sys.path.insert(0, p)

import baladiya_pb2               # noqa: E402  (généré par grpc_tools.protoc)
import baladiya_pb2_grpc          # noqa: E402
from backend.tunisovereign_core.baladiya_ml import train_default_engine  # noqa: E402
from simulator.baladiya_simulator import verify_signature               # noqa: E402

log = logging.getLogger("baladiya-grpc")


# ---------------------------------------------------------------------------
# Enregistrement dans Django (optionnel : actif seulement si Django est configuré)
# Variable d'environnement : DJANGO_SETTINGS_MODULE=<module settings de l'Étudiant 1>
# ---------------------------------------------------------------------------
def _setup_django():

    mode = os.getenv(
        "BALADIYA_TELEMETRY_STORE", "MEMORY"
    ).strip().upper()

    if mode == "MEMORY":
        return None

    if mode != "DJANGO":
        raise ValueError("Unknown telemetry storage mode")

    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "baladiya_trust.settings"
    )

    import django
    django.setup()

    from core import models

    return models


DJANGO_MODELS = _setup_django()


def save_to_django(p: dict, result: dict) -> None:

    if DJANGO_MODELS is None:
        return

    from django.db import close_old_connections

    close_old_connections()

    try:
        evaluation = {
            "chantier_code": p["chantier_code"],
            "is_anomaly": bool(result["is_anomaly"]),
            "anomaly_type": str(result["anomaly_type"]),
            "severity": str(result["severity"]),
            "anomaly_score": float(result["anomaly_score"]),
            "avancement_prevu_7j": float(
                result["avancement_prevu_7j"]
            )
        }

        DJANGO_MODELS.ChantierTelemetryReading.objects.create(
            chantier_code=p["chantier_code"],
            governorate=p["governorate"],
            packet={
                k: v for k, v in p.items()
                if k != "signature_hmac"
            },
            evaluation=evaluation,
            is_anomaly=evaluation["is_anomaly"],
            anomaly_type=evaluation["anomaly_type"],
            severity=evaluation["severity"],
            data_source="SIMULATED_TELEMETRY"
        )

    finally:
        close_old_connections()


def get_persisted_evaluation(chantier_code):

    from django.db import close_old_connections

    close_old_connections()

    try:
        reading = (
            DJANGO_MODELS.ChantierTelemetryReading.objects
            .filter(chantier_code=chantier_code)
            .first()
        )

        return reading.evaluation if reading else None

    finally:
        close_old_connections()


def packet_to_dict(pkt) -> dict:
    return {
        "chantier_code": pkt.chantier_code,
        "governorate": pkt.governorate,
        "latitude": pkt.latitude,
        "longitude": pkt.longitude,
        "avancement_pct": pkt.avancement_pct,
        "budget_verse_pct": pkt.budget_verse_pct,
        "depense_jour_tnd": pkt.depense_jour_tnd,
        "iso_timestamp": pkt.iso_timestamp,
        "signature_hmac": pkt.signature_hmac,
    }


class ChantierTelemetryServicer(baladiya_pb2_grpc.ChantierTelemetryServiceServicer):
    def __init__(self):
        log.info("Entraînement du modèle IsolationForest...")
        self.engine = train_default_engine()
        self.last_result: dict[str, dict] = {}
        log.info("Modèle prêt.")

    # ----- Client-streaming -----
    def StreamTelemetry(self, request_iterator, context):
        accepted = rejected = anomalies = 0
        critical = False
        flagged: list[str] = []
        for pkt in request_iterator:
            p = packet_to_dict(pkt)
            if not verify_signature(p):
                rejected += 1
                continue
            accepted += 1
            result = self.engine.score_packet(p)
            try:
                save_to_django(p, result)
            except Exception:
                log.exception("Telemetry persistence failed")
                context.abort(
                    grpc.StatusCode.INTERNAL,
                    "Telemetry persistence failed"
                )

            self.last_result[p["chantier_code"]] = result
            if result["is_anomaly"]:
                anomalies += 1
                critical = critical or result["severity"] == "CRITICAL"
                if p["chantier_code"] not in flagged:
                    flagged.append(p["chantier_code"])
                log.warning("ANOMALIE %s : %s (%s) score=%.3f", p["chantier_code"],
                            result["anomaly_type"], result["severity"], result["anomaly_score"])
        return baladiya_pb2.IngestAck(accepted_count=accepted, rejected_count=rejected,
                                      anomaly_count=anomalies, anomaly_triggered=critical,
                                      flagged_chantiers=flagged)

    # ----- Unary -----
    def EvaluateChantier(self, request, context):
        if DJANGO_MODELS is not None:
            r = get_persisted_evaluation(
                request.chantier_code
            )
        else:
            r = self.last_result.get(
                request.chantier_code
            )
        if r is None:
            context.abort(grpc.StatusCode.NOT_FOUND,
                          f"Aucun relevé reçu pour {request.chantier_code}")
        return baladiya_pb2.EvaluationResponse(
            chantier_code=r["chantier_code"],
            status="ANOMALIE" if r["is_anomaly"] else "NORMAL",
            anomaly_type=r["anomaly_type"],
            severity=r["severity"],
            anomaly_score=r["anomaly_score"],
            avancement_prevu_7j=r["avancement_prevu_7j"],
        )


def create_server(port: int = 50051) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    baladiya_pb2_grpc.add_ChantierTelemetryServiceServicer_to_server(ChantierTelemetryServicer(), server)
    server.add_insecure_port(f"[::]:{port}")
    return server


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    port = int(os.getenv("GRPC_PORT", "50051"))
    srv = create_server(port)
    srv.start()
    log.info("Serveur gRPC Baladiya-Trust démarré sur le port %d (Ctrl+C pour arrêter)", port)
    srv.wait_for_termination()

# Baladiya-Trust - Technical responsibilities: Houmli Rawen
