# Baladiya-Trust — Partie Étudiant 2 : gRPC, simulateur & Machine Learning

Branche Git : `feature/grpc-ml`

## Fichiers ajoutés

| Fichier | Rôle |
|---|---|
| `protos/baladiya.proto` | Contrat gRPC (proto3) : messages `ChantierPacket`, RPC `StreamTelemetry` (client-streaming) et `EvaluateChantier` (unary) |
| `simulator/baladiya_simulator.py` | Simulateur de 18 chantiers municipaux (6 gouvernorats, 60 jours) : GPS, avancement, budget versé, dépenses + anomalies injectées + signature HMAC |
| `backend/tunisovereign_core/baladiya_ml.py` | IsolationForest, Rolling Z-Score, prévision d'avancement, Precision / Recall / F1 |
| `grpc_service/baladiya_server.py` | Serveur gRPC (port 50051) : vérifie la signature, détecte les anomalies, enregistre dans Django si configuré |
| `grpc_service/baladiya_client.py` | Client gRPC : envoie le flux simulé puis interroge un chantier |
| `grpc_service/benchmark_rest_vs_grpc.py` | Benchmark REST (JSON) vs gRPC (Protobuf) |
| `tests/test_baladiya_grpc_ml.py` | 11 tests unitaires (pytest) |

## Lancer (depuis la racine du projet, venv activé)

```bash
# 1. Générer les stubs Python à partir du .proto
python -m grpc_tools.protoc -I./protos --python_out=./grpc_service --grpc_python_out=./grpc_service ./protos/baladiya.proto

# 2. Tester le simulateur et le ML
python simulator/baladiya_simulator.py
python backend/tunisovereign_core/baladiya_ml.py

# 3. Serveur gRPC (terminal 1) puis client (terminal 2)
python grpc_service/baladiya_server.py
python grpc_service/baladiya_client.py

# 4. Benchmark et tests
python grpc_service/benchmark_rest_vs_grpc.py
python -m pytest tests/test_baladiya_grpc_ml.py -v
```

## Anomalies du Track 4

| Type | Règle de simulation | Sévérité |
|---|---|---|
| `RETARD_TRANCHE` | budget versé > avancement + 20 % (seuil officiel Track 4) | CRITICAL |
| `GPS_HORS_SITE` | photo d'inspection à 3–6 km du chantier | CRITICAL / MEDIUM |
| `PIC_DEPENSES` | dépense du jour × 4 à 6 | MEDIUM |

## Résultats ML (entraînement seed 42, test seed 7 : 1080 relevés)

| Méthode | Precision | Recall | F1 |
|---|---|---|---|
| **IsolationForest** | **0.808** | **0.894** | **0.848** |
| Rolling Z-Score (dépenses) | 0.455 | 0.213 | 0.290 |
| Hybride (IF ou Z) | 0.656 | 0.894 | 0.757 |
| Règles métier (seuils) | 1.000 | 0.872 | 0.932 |

IsolationForest détecte 100 % des retards de tranche et des GPS hors site, et 69 % des pics de dépenses.
Le serveur utilise IsolationForest (meilleur F1 sans connaître les seuils à l'avance).

## Intégration Django (avec l'Étudiant 1)

Le serveur enregistre automatiquement dans `TelemetryReading` et `AnomalyAndForecastEvent` si la variable
`DJANGO_SETTINGS_MODULE` est définie et que le chantier existe dans `ResourceNodePlot` (champ `node_code` = code du chantier).
Sinon il fonctionne sans base de données.

<!-- Baladiya-Trust - Technical responsibilities: Houmli Rawen -->
