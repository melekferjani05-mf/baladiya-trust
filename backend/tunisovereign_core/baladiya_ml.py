"""
Baladiya-Trust - Module ML de détection d'anomalies & prévision (Étudiant 2)

1. IsolationForest (non supervisé) sur 3 caractéristiques par relevé :
     - ecart_avancement = budget_verse_pct - avancement_pct
     - distance_km      = distance entre la photo GPS et le site du chantier
     - depense_ratio    = dépense du jour / médiane des 7 jours précédents
2. Rolling Z-Score : z = (x - moyenne glissante 7 j) / écart-type glissant 7 j  -> |z| > 3 = anomalie
3. Forecasting : régression linéaire sur les 7 derniers jours -> avancement prévu à +7 jours
4. Évaluation : Precision, Recall, F1-Score par rapport aux anomalies injectées par le simulateur.

Lancer :  python backend/tunisovereign_core/baladiya_ml.py
"""
from __future__ import annotations

import math
import os
import sys
from collections import defaultdict, deque

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

# Permet d'importer le simulateur depuis la racine du projet
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from simulator.baladiya_simulator import build_chantiers, simulate  # noqa: E402

FEATURES = ["ecart_avancement", "distance_km", "depense_ratio"]
SEUIL_RETARD = 20.0   # seuil officiel Track 4 : retard > 20 % vs tranche versée
SEUIL_GPS_KM = 1.0    # photo à plus de 1 km du site
SEUIL_DEPENSE = 3.0   # dépense > 3x la médiane habituelle
SEUIL_Z = 3.0
WINDOW = 7


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Distance en km entre deux points GPS (formule de Haversine)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def add_features(df: pd.DataFrame, chantiers=None) -> pd.DataFrame:
    """Calcule les caractéristiques ML + le Rolling Z-Score pour un DataFrame de relevés."""
    chantiers = chantiers or build_chantiers()
    df = df.sort_values(["chantier_code", "jour"]).copy()
    df["ecart_avancement"] = df["budget_verse_pct"] - df["avancement_pct"]
    df["distance_km"] = [
        haversine_km(r.latitude, r.longitude,
                     chantiers[r.chantier_code].site_lat, chantiers[r.chantier_code].site_lon)
        for r in df.itertuples()
    ]
    g = df.groupby("chantier_code")["depense_jour_tnd"]
    # Statistiques glissantes calculées sur les jours PRÉCÉDENTS (shift(1)) : pas de triche
    med = g.transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=3).median())
    mean = g.transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=3).mean())
    std = g.transform(lambda s: s.shift(1).rolling(WINDOW, min_periods=3).std())
    df["depense_ratio"] = (df["depense_jour_tnd"] / med).fillna(1.0)
    df["zscore_depense"] = ((df["depense_jour_tnd"] - mean) / std.replace(0, np.nan)).fillna(0.0)
    return df


def classify(ecart: float, distance: float, ratio: float) -> tuple[str, str]:
    """Donne un type et une sévérité lisibles à une anomalie détectée."""
    if ecart > SEUIL_RETARD:
        return "RETARD_TRANCHE", "CRITICAL"
    if distance > SEUIL_GPS_KM:
        return "GPS_HORS_SITE", "CRITICAL" if distance > 2 else "MEDIUM"
    if ratio > SEUIL_DEPENSE:
        return "PIC_DEPENSES", "MEDIUM"
    return "ATYPIQUE", "LOW"


def forecast_avancement(historique: list[float], horizon: int = 7) -> float:
    """Prévision : droite de tendance sur les 7 derniers jours, prolongée de `horizon` jours."""
    h = list(historique)[-WINDOW:]
    if len(h) < 2:
        return float(h[-1]) if h else 0.0
    x = np.arange(len(h))
    pente, origine = np.polyfit(x, h, 1)
    return float(min(100.0, max(h[-1], origine + pente * (len(h) - 1 + horizon))))


class BaladiyaAnomalyEngine:
    """Moteur ML utilisé par le serveur gRPC (entraînement + scoring en ligne)."""

    def __init__(self, contamination: float = 0.05, random_state: int = 42):
        self.model = IsolationForest(n_estimators=200, contamination=contamination,
                                     random_state=random_state)
        self.chantiers = build_chantiers()
        self.history: dict[str, deque] = defaultdict(lambda: deque(maxlen=14))
        self.fitted = False

    # ---------- Entraînement / évaluation hors ligne ----------
    def fit(self, df: pd.DataFrame) -> "BaladiyaAnomalyEngine":
        self.model.fit(df[FEATURES].values)
        self.fitted = True
        return self

    def predict_df(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["if_score"] = self.model.decision_function(out[FEATURES].values)
        out["pred_if"] = (self.model.predict(out[FEATURES].values) == -1).astype(int)
        out["pred_zscore"] = (out["zscore_depense"].abs() > SEUIL_Z).astype(int)
        out["pred_regles"] = ((out["ecart_avancement"] > SEUIL_RETARD)
                              | (out["distance_km"] > SEUIL_GPS_KM)
                              | (out["depense_ratio"] > SEUIL_DEPENSE)).astype(int)
        out["pred_hybride"] = (out["pred_if"] | out["pred_zscore"]).astype(int)
        return out

    # ---------- Scoring en ligne (1 paquet reçu par gRPC) ----------
    def score_packet(self, p: dict) -> dict:
        code = p["chantier_code"]
        ch = self.chantiers.get(code)
        hist = self.history[code]
        prev_dep = [h["depense_jour_tnd"] for h in hist][-WINDOW:]

        ecart = p["budget_verse_pct"] - p["avancement_pct"]
        distance = haversine_km(p["latitude"], p["longitude"], ch.site_lat, ch.site_lon) if ch else 0.0
        if len(prev_dep) >= 3:
            ratio = p["depense_jour_tnd"] / max(1.0, float(np.median(prev_dep)))
            sd = float(np.std(prev_dep, ddof=1)) or 1.0
            z = (p["depense_jour_tnd"] - float(np.mean(prev_dep))) / sd
        else:
            ratio, z = 1.0, 0.0

        x = np.array([[ecart, distance, ratio]])
        score = float(self.model.decision_function(x)[0])
        # Décision = IsolationForest (meilleur F1 au benchmark) ; le z-score est renvoyé à titre d'info
        # predict() == -1  <=>  decision_function() < 0  : un seul calcul au lieu de deux
        is_anomaly = score < 0
        a_type, severity = classify(ecart, distance, ratio) if is_anomaly else ("AUCUNE", "LOW")

        hist.append(p)
        prevision = forecast_avancement([h["avancement_pct"] for h in hist])
        return {
            "chantier_code": code,
            "is_anomaly": is_anomaly,
            "anomaly_type": a_type,
            "severity": severity,
            "anomaly_score": round(score, 4),
            "zscore_depense": round(z, 2),
            "ecart_avancement": round(ecart, 2),
            "distance_km": round(distance, 3),
            "depense_ratio": round(ratio, 2),
            "avancement_prevu_7j": round(prevision, 2),
        }


def evaluate(pred: pd.Series, truth: pd.Series) -> dict:
    tn, fp, fn, tp = confusion_matrix(truth, pred, labels=[0, 1]).ravel()
    return {
        "precision": round(precision_score(truth, pred, zero_division=0), 3),
        "recall": round(recall_score(truth, pred, zero_division=0), 3),
        "f1": round(f1_score(truth, pred, zero_division=0), 3),
        "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
    }


def train_default_engine() -> BaladiyaAnomalyEngine:
    """Entraîne le moteur sur des données simulées (utilisé au démarrage du serveur gRPC)."""
    df = add_features(simulate(seed=42))
    return BaladiyaAnomalyEngine().fit(df)


# ---------------------------------------------------------------------------
# Point d'entrée simple pour les autres modules (agent LangGraph, MCP, Django, dashboard)
# ---------------------------------------------------------------------------
_ENGINE: BaladiyaAnomalyEngine | None = None


def get_engine() -> BaladiyaAnomalyEngine:
    """Moteur partagé, entraîné une seule fois au premier appel (~1-2 s)."""
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = train_default_engine()
    return _ENGINE


def detect_anomaly(packet: dict) -> dict:
    """
    Analyse UN relevé de chantier et renvoie le diagnostic.

    Entrée (dict) :
        chantier_code (str), latitude (float), longitude (float),
        avancement_pct (float 0-100), budget_verse_pct (float 0-100), depense_jour_tnd (float)
        [governorate, iso_timestamp : optionnels]
    Sortie (dict) :
        is_anomaly (bool), anomaly_type (AUCUNE / RETARD_TRANCHE / GPS_HORS_SITE / PIC_DEPENSES / ATYPIQUE),
        severity (LOW / MEDIUM / CRITICAL), anomaly_score (float, < 0 = anormal),
        ecart_avancement, distance_km, depense_ratio, zscore_depense, avancement_prevu_7j
    """
    return get_engine().score_packet(packet)


def run_benchmark() -> pd.DataFrame:
    """Entraîne sur un jeu (seed 42) et évalue sur un AUTRE jeu (seed 7) -> évaluation honnête."""
    train = add_features(simulate(seed=42))
    test = add_features(simulate(seed=7))
    engine = BaladiyaAnomalyEngine().fit(train)
    res = engine.predict_df(test)
    rows = {
        "IsolationForest": evaluate(res["pred_if"], res["is_anomaly"]),
        "Rolling Z-Score (dépenses)": evaluate(res["pred_zscore"], res["is_anomaly"]),
        "Hybride (IF OU Z-Score)": evaluate(res["pred_hybride"], res["is_anomaly"]),
        "Règles métier (seuils)": evaluate(res["pred_regles"], res["is_anomaly"]),
    }
    table = pd.DataFrame(rows).T
    # Détail : quel type d'anomalie IsolationForest attrape-t-il ?
    anomalies = res[res["is_anomaly"] == 1]
    print("\nRappel IsolationForest par type d'anomalie :")
    print(anomalies.groupby("anomaly_type")["pred_if"].mean().round(3).to_string())
    return table


if __name__ == "__main__":
    print("=== Baladiya-Trust : évaluation du module ML ===")
    table = run_benchmark()
    print("\n" + table.to_string())

    # Exemple de prévision
    df = simulate(seed=42)
    code = df["chantier_code"].iloc[0]
    serie = df[df["chantier_code"] == code].sort_values("jour")["avancement_pct"].tolist()[:30]
    print(f"\nPrévision {code} : avancement jour 29 = {serie[-1]:.1f} % "
          f"-> prévu à +7 jours = {forecast_avancement(serie):.1f} %")

# Baladiya-Trust - Technical responsibilities: Houmli Rawen
