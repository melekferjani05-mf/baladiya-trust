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
    if not os.getenv("DJANGO_SETTINGS_MODULE"):
        return None
    try:
        import django
        sys.path.insert(0, os.path.join(ROOT, "backend"))
        django.setup()
        from tunisovereign_core import models  # adapter si l'app porte un autre nom
        return models
    except Exception as exc:  # Django pas prêt : on continue sans base de données
        log.warning("Django non disponible, télémétrie non enregistrée (%s)", exc)
        return None


DJANGO_MODELS = _setup_django()


def save_to_django(p: dict, result: dict) -> None:
    """Enregistre le relevé (TelemetryReading) et l'anomalie éventuelle (AnomalyAndForecastEvent)."""
    if DJANGO_MODELS is None:
        return
    from datetime import datetime
    m = DJANGO_MODELS
    node = m.ResourceNodePlot.objects.filter(node_code=p["chantier_code"]).first()
    if node is None:          # le chantier doit exister en base (créé par l'Étudiant 1)
        return
    ts = datetime.fromisoformat(p["iso_timestamp"])
    for metric, value in (("PROGRESS", p["avancement_pct"]),
                          ("BUDGET", p["budget_verse_pct"]),
                          ("SPENDING", p["depense_jour_tnd"])):
        m.TelemetryReading.objects.create(node=node, timestamp=ts, metric_type=metric,
                                          value=value, ingestion_protocol="gRPC")
    if result["is_anomaly"]:
        m.AnomalyAndForecastEvent.objects.create(
            node=node,
            anomaly_type=result["anomaly_type"],
            severity=result["severity"],
            isolation_forest_score=result["anomaly_score"],
            forecasted_deficit_24h=result["avancement_prevu_7j"],
        )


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
            self.last_result[p["chantier_code"]] = result
            save_to_django(p, result)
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
        r = self.last_result.get(request.chantier_code)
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
