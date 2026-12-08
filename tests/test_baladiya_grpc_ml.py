"""
Tests unitaires - Étudiant 2 (simulateur, ML, gRPC)
Lancer :  python -m pytest tests/test_baladiya_grpc_ml.py -v
"""
import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "grpc_service"))

from backend.tunisovereign_core.baladiya_ml import (  # noqa: E402
    add_features, classify, evaluate, forecast_avancement, haversine_km,
    run_benchmark, train_default_engine)
from simulator.baladiya_simulator import (  # noqa: E402
    build_chantiers, iter_packets, simulate, verify_signature)


# ---------------- Simulateur ----------------
def test_simulateur_reproductible():
    a, b = simulate(seed=42), simulate(seed=42)
    assert a.equals(b)


def test_simulateur_injecte_des_anomalies():
    df = simulate()
    taux = df["is_anomaly"].mean()
    assert 0.02 < taux < 0.10
    assert set(df["anomaly_type"]) == {"AUCUNE", "RETARD_TRANCHE", "GPS_HORS_SITE", "PIC_DEPENSES"}


def test_avancement_entre_0_et_100():
    df = simulate()
    assert df["avancement_pct"].between(0, 100).all()
    assert df["budget_verse_pct"].between(0, 100).all()


def test_signature_hmac_valide_et_falsifiee():
    p = next(iter_packets())
    assert verify_signature(p)
    p["budget_verse_pct"] += 30          # quelqu'un modifie le paquet
    assert not verify_signature(p)


# ---------------- ML ----------------
def test_haversine_tunis_kairouan():
    d = haversine_km(36.8065, 10.1815, 35.6781, 10.0963)
    assert 120 < d < 130                 # ~ 126 km


def test_classify_retard_tranche_critique():
    assert classify(ecart=40, distance=0.01, ratio=1.0) == ("RETARD_TRANCHE", "CRITICAL")


def test_forecast_progression_lineaire():
    assert forecast_avancement([10, 12, 14, 16, 18, 20, 22], horizon=7) == pytest.approx(36, abs=0.5)


def test_moteur_detecte_un_retard_de_tranche():
    engine = train_default_engine()
    ch = next(iter(build_chantiers().values()))
    base = {"chantier_code": ch.code, "governorate": ch.governorate,
            "latitude": ch.site_lat, "longitude": ch.site_lon, "iso_timestamp": "2026-09-01T09:00:00"}
    for i in range(7):                   # une semaine normale
        engine.score_packet({**base, "avancement_pct": 10 + i, "budget_verse_pct": 12 + i,
                             "depense_jour_tnd": 2000})
    r = engine.score_packet({**base, "avancement_pct": 20, "budget_verse_pct": 60,
                             "depense_jour_tnd": 2000})
    assert r["is_anomaly"] and r["anomaly_type"] == "RETARD_TRANCHE"


def test_isolation_forest_f1_suffisant():
    table = run_benchmark()
    assert table.loc["IsolationForest", "f1"] >= 0.7


def test_evaluate_metriques():
    m = evaluate([1, 1, 0, 0], [1, 0, 1, 0])
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["f1"] == 0.5


# ---------------- gRPC (nécessite les stubs générés) ----------------
def test_grpc_stream_et_unary():
    pytest.importorskip("baladiya_pb2", reason="Générer d'abord les stubs avec grpc_tools.protoc")
    import grpc
    import baladiya_pb2
    import baladiya_pb2_grpc
    from baladiya_server import create_server

    srv = create_server(50099)
    srv.start()
    try:
        df = simulate(seed=7)
        with grpc.insecure_channel("localhost:50099") as ch:
            stub = baladiya_pb2_grpc.ChantierTelemetryServiceStub(ch)
            ack = stub.StreamTelemetry(baladiya_pb2.ChantierPacket(**p) for p in iter_packets(df))
            assert ack.accepted_count == len(df)
            assert ack.anomaly_count > 0
            rep = stub.EvaluateChantier(baladiya_pb2.ChantierRequest(chantier_code=df["chantier_code"].iloc[0]))
            assert rep.status in ("NORMAL", "ANOMALIE")
    finally:
        srv.stop(0)

# Baladiya-Trust - Technical responsibilities: Houmli Rawen
