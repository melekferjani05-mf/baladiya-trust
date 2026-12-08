# Baladiya-Trust - Experimental Evaluation Results

Evaluation date: December 7, 2026
Environment: Windows, Python 3.14.7
Branch: integration/baladiya-trust

## 1. Transport Benchmark

Dataset: 5400 synthetic construction telemetry readings
per protocol.

| Protocol | Time (s) | Packets/s | Message size (bytes) |
|---|---:|---:|---:|
| REST JSON | 2.23 | 2424 | 311 |
| gRPC Unary | 7.69 | 702 | 155 |
| gRPC Client-Streaming | 0.60 | 9039 | 155 |

### Observed performance

- gRPC streaming throughput: approximately 3.7x REST.
- Protobuf message size reduction: 50.2%.
- Transmission time reduction versus REST: 73.1%.
- gRPC unary was slower than REST in this benchmark.

These results describe this specific local benchmark,
not universal production performance.

## 2. Machine Learning Evaluation

Test dataset: 1080 synthetic telemetry readings.

47 anomalous readings and 1033 normal readings.

| Method | Precision | Recall | F1 | TP | FP | FN | TN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0.808 | 0.894 | 0.848 | 42 | 10 | 5 | 1023 |
| Rolling Z-Score | 0.455 | 0.213 | 0.290 | 10 | 12 | 37 | 1021 |
| Hybrid IF or Z | 0.656 | 0.894 | 0.757 | 42 | 22 | 5 | 1011 |
| Business rules | 1.000 | 0.872 | 0.932 | 41 | 0 | 6 | 1033 |

### Recall by anomaly category

| Category | Recall |
|---|---:|
| GPS_HORS_SITE | 1.000 |
| PIC_DEPENSES | 0.688 |
| RETARD_TRANCHE | 1.000 |

Isolation Forest detected 42 of 47 labeled anomalies.

The business-rule baseline achieved the highest F1-score
on this rule-generated synthetic dataset.

Isolation Forest achieved the highest F1-score among
the evaluated ML and statistical approaches.

## 3. Forecasting

Construction project: TUN-ECL-001

| Indicator | Value |
|---|---:|
| Observed progress on day 29 | 26.5% |
| Predicted progress on day 36 | 31.8% |
| Forecast horizon | 7 days |
| Predicted progress increase | 5.3 percentage points |

The prediction is not a verified future observation.
Forecast accuracy was not measured in this execution.

## 4. Software Test Results

| Test suite | Passed |
|---|---:|
| Pytest | 131 |
| Django | 26 |
| Total | 157 |

Recorded failures: 0.

These results were obtained across two separate suites.

## 5. Functional Validation

| Scenario | Result |
|---|---|
| LangGraph to FastMCP | Validated |
| FastMCP to gRPC | Validated |
| Critical anomaly detection | RETARD_TRANCHE |
| Agent anomaly decision | REQUIRES_REVIEW |
| Persistent telemetry recovery | Validated using SQLite |
| PostgreSQL agent checkpoints | Validated |
| Authenticated human approval | Validated |
| Blockchain voting | Simulation |

## 6. Reproducibility

python grpc_service/benchmark_rest_vs_grpc.py

python backend/tunisovereign_core/baladiya_ml.py

## 7. Limitations

- Synthetic telemetry dataset.
- Local benchmark environment.
- Network latency not independently isolated.
- No repeated benchmark distribution recorded.
- Forecast accuracy not independently measured.
- No real municipal financial settlement.
- Final dashboard and deployment integration pending.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
