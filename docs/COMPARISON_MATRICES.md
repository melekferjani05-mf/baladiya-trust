# Baladiya-Trust - Comparative Analysis Matrices

## DS2 2026-2027 - Track 4

## 1. Multi-Protocol Comparison

| Criterion | REST | gRPC | GraphQL | MCP |
|---|---|---|---|---|
| Data format | JSON | Protocol Buffers | Usually JSON | JSON-RPC 2.0 |
| Transport | HTTP | HTTP/2 | Usually HTTP | stdio or HTTP |
| Contract | Endpoints and serializers | .proto schema | Typed GraphQL schema | Tools and resources |
| Communication | Request-response | Unary and streaming | Queries and mutations | Agent tool calls |
| Streaming | External mechanisms | Native RPC streaming | Subscriptions | Transport-dependent |
| Payload | Text-based | Compact binary | Requested fields | Structured messages |
| Typical use | CRUD and authentication | Telemetry and service calls | Relational queries | AI tool integration |
| Project use | Proposals, budgets and JWT | Construction telemetry | Dashboard queries | LangGraph tools |
| Validation | Validated | Validated | Pending | Validated |

### Architectural justification

REST is appropriate for authenticated municipal business operations.

gRPC provides typed binary communication and client-streaming
for construction telemetry ingestion.

GraphQL is intended to support flexible dashboard queries
without requiring a separate endpoint for every data combination.

MCP provides a standardized interface between the AI agent
and reusable domain tools, resources and prompts.

These protocols are complementary rather than interchangeable.

## 2. Software Architecture Comparison

| Criterion | Monolithic | SOA | Microservices | Agentic |
|---|---|---|---|---|
| Organization | Single application | Business services | Autonomous services | Agent and tools |
| Coupling | Often strong | Contract-based | API-based | Tool-based |
| Deployment | Global | Variable | Independent | Variable |
| Decision model | Business rules | Service orchestration | Distributed business logic | Stateful adaptive workflow |
| State management | Centralized | Variable | Distributed | Checkpoints |
| Scalability | Application-level | Service-level possible | Service-level | Component-dependent |
| Complexity | Low to medium | Medium | High | High |
| Main advantage | Simplicity | Interoperability | Independent evolution | Adaptive orchestration |
| Main limitation | Tight coupling | Governance overhead | Distributed complexity | Validation and reliability |

### Selected architecture

Baladiya-Trust combines service-oriented and agentic principles.

The implementation uses:

- A modular Django business backend.
- A distinct gRPC telemetry service.
- A separate FastMCP server.
- A cyclic LangGraph orchestration engine.
- Reusable Python Agent Skills.
- Persistent state and domain data.

The integrated prototype is not claimed to be a fully
independently deployed microservices architecture.

## 3. Workflow Orchestration Comparison

| Criterion | Classical Python Script | n8n | LangGraph |
|---|---|---|---|
| Conditional routing | Manual | Supported | Graph-based |
| Cyclic workflow | Manual | Possible | Supported |
| State management | Custom | Workflow-dependent | StateGraph |
| Persistence | Custom | Configuration-dependent | Checkpointers |
| Human approval | Custom | Workflow-dependent | Interrupt and resume |
| AI tool orchestration | Custom | Supported | Supported |
| Best project role | Simulation and processing | Boundary automation | Stateful AI reasoning |

### Selected approach

LangGraph is used for the internal reasoning loop,
conditional routing, policy validation and self-correction.

n8n is reserved for external notifications, webhooks
and boundary workflow automation.

High-frequency gRPC telemetry and the internal MCP reasoning
loop should not be routed through n8n.

n8n integration remains pending in the current branch.

## 4. Machine Learning Evaluation

### Evaluation context

- Training seed: 42.
- Test seed: 7.
- Synthetic construction telemetry.
- 18 projects across 6 governorates.
- 1080 test readings.

### Reported evaluation metrics

| Method | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Isolation Forest | 0.808 | 0.894 | 0.848 |
| Rolling Z-Score | 0.455 | 0.213 | 0.290 |
| Hybrid IF or Z | 0.656 | 0.894 | 0.757 |
| Business rules | 1.000 | 0.872 | 0.932 |

### Isolation Forest recall by anomaly category

| Anomaly | Recall |
|---|---:|
| GPS_HORS_SITE | 1.000 |
| PIC_DEPENSES | 0.688 |
| RETARD_TRANCHE | 1.000 |

Isolation Forest provides the highest reported F1-score
among the evaluated ML and statistical approaches.

The business-rule baseline achieves a higher F1-score
on this synthetic dataset, where anomaly generation
is based on known domain rules.

These metrics are reported in README_ETUDIANT2.md.
They do not establish equivalent performance on real
municipal construction data.

## 5. Participatory Funding Comparison

| Criterion | Traditional Funding | Majority Voting | Quadratic Funding |
|---|---|---|---|
| Main allocation signal | Institutional decision | Number of votes | Individual contributions |
| Citizen participation | Variable | Direct | Direct |
| Contributor diversity | Not directly rewarded | Through voter counts | Explicitly rewarded |
| Budget constraints | Required | Required | Required |
| Manipulation risks | Governance abuse | Fake accounts | Sybil attacks and collusion |
| Human oversight | Required by policy | Depends on rules | Required in this project |

### Quadratic Funding Example

Three distinct contributors provide 1000 TND each.

Total citizen contributions: 3000 TND.

Theoretical quadratic funding: 9000 TND.

Requested municipal matching: 6000 TND.

For a project estimated at 4500 TND, the policy gate
limits municipal matching to 1500 TND, provided that
the available municipal budget is sufficient.

Final proposed funding: 4500 TND.

Human approval remains mandatory.

No actual financial transfer is executed.

## 6. Recorded Software Validation

| Component | Passed tests |
|---|---:|
| AI agent and previous integrations | 115 |
| gRPC and Machine Learning | 11 |
| gRPC and FastMCP integration | 5 |
| Django REST and JWT | 22 |
| Persistent telemetry | 4 |
| Total | 157 |

These results represent two separate validated test suites:
131 Pytest tests and 26 Django tests.

### Functional integration evidence

| Scenario | Recorded result |
|---|---|
| LangGraph to FastMCP | Validated |
| FastMCP to gRPC | Validated |
| gRPC client-streaming and unary RPC | Validated |
| Critical construction anomaly | RETARD_TRANCHE |
| Agent response | REQUIRES_REVIEW |
| Django telemetry persistence | Validated with SQLite |
| Recovery after gRPC restart | Validated |
| PostgreSQL agent checkpoint recovery | Validated |
| Authenticated auditor decision | Validated |
| Blockchain voting | Local simulation |
| Real on-chain settlement | Not validated |
| GraphQL, SSE and dashboard | Pending integration |
| Docker orchestration | Not validated |

## 7. Protocol Performance Benchmark

Benchmark implementation:

grpc_service/benchmark_rest_vs_grpc.py

The benchmark compares REST/JSON and gRPC/Protobuf.

To reproduce the benchmark:

python grpc_service/benchmark_rest_vs_grpc.py

Numerical latency, throughput and payload-size results
must be taken from an actual benchmark execution.

No numerical performance advantage is claimed
without recorded measurements.

## 8. Conclusion

The architecture combines multiple communication protocols
according to their respective responsibilities.

LangGraph and FastMCP provide stateful AI orchestration.
gRPC supports typed telemetry communication.
Django manages persistent business entities and authentication.
Machine Learning identifies construction anomalies.

The prototype demonstrates validated service integration,
while clearly distinguishing simulations and pending components
from the implemented and tested functionality.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
