"""
Baladiya-Trust - Simulateur de chantiers municipaux (Étudiant 2)

Génère, pour plusieurs chantiers répartis dans des gouvernorats tunisiens :
  - la position GPS des inspections (photos géo-taguées),
  - l'avancement des travaux (%),
  - la part du budget versée à l'entrepreneur (%),
  - la dépense déclarée par jour (TND).

Données NORMALES  : l'avancement suit le budget versé, GPS sur le site, dépenses régulières.
Anomalies injectées (étiquette is_anomaly = 1) :
  - RETARD_TRANCHE : budget versé > avancement + 20 %  (seuil officiel du Track 4)
  - GPS_HORS_SITE  : photo prise à plusieurs km du chantier
  - PIC_DEPENSES   : dépense du jour 4 à 6 fois plus élevée que d'habitude

random seed fixe (42) => résultats reproductibles.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

SEED = 42
HMAC_KEY = os.getenv("BALADIYA_HMAC_KEY", "baladiya-trust-hmac").encode()
START_DATE = datetime(2026, 9, 1, 9, 0, 0)  # date fixe => reproductible

# Gouvernorat -> coordonnées approximatives du centre-ville
GOVERNORATES = {
    "Tunis": (36.8065, 10.1815),
    "Kasserine": (35.1676, 8.8365),
    "Sidi Bouzid": (35.0382, 9.4849),
    "Gafsa": (34.4250, 8.7842),
    "Kairouan": (35.6781, 10.0963),
    "Jendouba": (36.5011, 8.7802),
}

# Types de travaux publics -> (code, budget min, budget max en TND)
WORK_TYPES = {
    "ECL": ("Éclairage public", 80_000, 250_000),
    "ROU": ("Route / voirie", 300_000, 1_200_000),
    "ECO": ("Rénovation école", 150_000, 600_000),
    "DEC": ("Collecte des déchets", 50_000, 200_000),
}


@dataclass
class Chantier:
    code: str
    governorate: str
    work_type: str
    site_lat: float
    site_lon: float
    budget_total_tnd: float
    duree_jours: int


def build_chantiers(n_par_gouvernorat: int = 3, seed: int = SEED) -> dict[str, Chantier]:
    """Crée le registre des chantiers (identique à chaque exécution grâce au seed)."""
    rng = np.random.default_rng(seed)
    chantiers: dict[str, Chantier] = {}
    counter = 1
    for gov, (lat, lon) in GOVERNORATES.items():
        for _ in range(n_par_gouvernorat):
            wt = rng.choice(list(WORK_TYPES))
            _, bmin, bmax = WORK_TYPES[wt]
            code = f"{gov[:3].upper()}-{wt}-{counter:03d}"
            chantiers[code] = Chantier(
                code=code,
                governorate=gov,
                work_type=str(wt),
                site_lat=lat + rng.uniform(-0.03, 0.03),
                site_lon=lon + rng.uniform(-0.03, 0.03),
                budget_total_tnd=float(round(rng.uniform(bmin, bmax), -3)),
                duree_jours=int(rng.integers(60, 120)),
            )
            counter += 1
    return chantiers


def sign_packet(code: str, avancement: float, budget: float, depense: float, ts: str) -> str:
    """Signature HMAC-SHA256 : garantit que le paquet n'a pas été modifié."""
    msg = f"{code}|{avancement:.2f}|{budget:.2f}|{depense:.2f}|{ts}".encode()
    return hmac.new(HMAC_KEY, msg, hashlib.sha256).hexdigest()


def verify_signature(p: dict) -> bool:
    expected = sign_packet(p["chantier_code"], p["avancement_pct"], p["budget_verse_pct"],
                           p["depense_jour_tnd"], p["iso_timestamp"])
    return hmac.compare_digest(expected, p.get("signature_hmac", ""))


def simulate(n_jours: int = 60, anomaly_rate: float = 0.05, seed: int = SEED,
             n_par_gouvernorat: int = 3) -> pd.DataFrame:
    """
    Simule n_jours de relevés quotidiens pour chaque chantier.
    Retourne un DataFrame (1 ligne = 1 relevé) avec les colonnes is_anomaly et anomaly_type.
    """
    rng = np.random.default_rng(seed)
    # Le registre des chantiers est toujours le même (seed 42) ; seul le bruit change avec `seed`
    chantiers = build_chantiers(n_par_gouvernorat)
    rows = []

    for ch in chantiers.values():
        vitesse = 100.0 / ch.duree_jours           # % d'avancement prévu par jour
        avancement = 0.0
        for jour in range(n_jours):
            # --- Comportement NORMAL ---
            # Avancement : vitesse moyenne + bruit (week-ends plus lents)
            weekend = (START_DATE + timedelta(days=jour)).weekday() >= 5
            pas = max(0.0, rng.normal(vitesse * (0.3 if weekend else 1.15), vitesse * 0.25))
            avancement = min(100.0, avancement + pas)
            # Budget versé : suit l'avancement avec un petit écart (avance de trésorerie)
            budget_verse = min(100.0, avancement + rng.uniform(0, 8))
            # Dépense du jour : proportionnelle au travail du jour + bruit
            depense = max(200.0, ch.budget_total_tnd * pas / 100 * rng.uniform(0.85, 1.15))
            # GPS : photo prise sur le site (~ quelques dizaines de mètres)
            lat = ch.site_lat + rng.normal(0, 0.0004)
            lon = ch.site_lon + rng.normal(0, 0.0004)

            anomaly_type = "AUCUNE"
            # --- Injection d'anomalies (jamais le jour 0, il faut un historique) ---
            if jour >= 7 and rng.random() < anomaly_rate:
                anomaly_type = str(rng.choice(["RETARD_TRANCHE", "GPS_HORS_SITE", "PIC_DEPENSES"]))
                if anomaly_type == "RETARD_TRANCHE":
                    # Tranche versée alors que les travaux n'avancent pas
                    budget_verse = min(100.0, avancement + rng.uniform(25, 45))
                elif anomaly_type == "GPS_HORS_SITE":
                    # Photo prise à 3-6 km du chantier (fausse preuve d'avancement)
                    angle = rng.uniform(0, 2 * np.pi)
                    dist_deg = rng.uniform(0.03, 0.06)
                    lat = ch.site_lat + dist_deg * np.cos(angle)
                    lon = ch.site_lon + dist_deg * np.sin(angle)
                else:  # PIC_DEPENSES
                    depense *= rng.uniform(4, 6)

            ts = (START_DATE + timedelta(days=jour)).isoformat()
            rows.append({
                "chantier_code": ch.code,
                "governorate": ch.governorate,
                "jour": jour,
                "iso_timestamp": ts,
                "latitude": round(float(lat), 6),
                "longitude": round(float(lon), 6),
                "avancement_pct": round(float(avancement), 2),
                "budget_verse_pct": round(float(budget_verse), 2),
                "depense_jour_tnd": round(float(depense), 2),
                "is_anomaly": int(anomaly_type != "AUCUNE"),
                "anomaly_type": anomaly_type,
            })

    df = pd.DataFrame(rows)
    df["signature_hmac"] = [
        sign_packet(r.chantier_code, r.avancement_pct, r.budget_verse_pct, r.depense_jour_tnd, r.iso_timestamp)
        for r in df.itertuples()
    ]
    return df


def iter_packets(df: pd.DataFrame | None = None):
    """Générateur de dictionnaires (1 par relevé), dans l'ordre chronologique."""
    if df is None:
        df = simulate()
    cols = ["chantier_code", "governorate", "latitude", "longitude", "avancement_pct",
            "budget_verse_pct", "depense_jour_tnd", "iso_timestamp", "signature_hmac"]
    for rec in df.sort_values(["jour", "chantier_code"])[cols].to_dict("records"):
        yield rec


if __name__ == "__main__":
    data = simulate()
    print(f"Chantiers simulés : {data['chantier_code'].nunique()}")
    print(f"Relevés générés   : {len(data)}")
    print(f"Anomalies injectées : {data['is_anomaly'].sum()} "
          f"({100 * data['is_anomaly'].mean():.1f} %)")
    print(data["anomaly_type"].value_counts().to_string())
    os.makedirs("data", exist_ok=True)
    data.to_csv("data/baladiya_telemetry.csv", index=False)
    print("CSV écrit : data/baladiya_telemetry.csv")

# Baladiya-Trust - Technical responsibilities: Houmli Rawen
