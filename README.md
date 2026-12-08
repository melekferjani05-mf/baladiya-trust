# Baladiya-Trust

## TuniSovereign-AI — DS2 2026–2027 — Track 4

### Participatory Municipal Budgeting, Quadratic Funding and Geo-Verified Public Works

Higher Institute of Management of Tunis (ISG Tunis)

Course: Service-Oriented Architecture

Instructor: Chaouki Bayoudhi

---

## 1. Project Overview

Baladiya-Trust is a multi-protocol agentic platform designed to improve transparency, citizen participation and accountability in Tunisian municipal public works.

The platform combines participatory budgeting, artificial intelligence, construction telemetry, anomaly detection, quadratic funding and blockchain-oriented trust mechanisms.

Citizens can submit proposals in Tunisian Darja or French. Municipal auditors can review funding recommendations and construction anomalies before financial decisions are made.

The project is an academic prototype. No real public funds are transferred.

## 2. Problem Statement

Municipal public works may suffer from:

- Limited visibility into municipal budget allocation.
- Delayed infrastructure projects.
- Duplicate citizen proposals.
- Discrepancies between construction progress and released funds.
- Insufficient citizen participation.
- Lack of transparent monitoring mechanisms.

Baladiya-Trust addresses these issues through an integrated software architecture.

## 3. Project Objectives

- Understand citizen proposals in Tunisian Darja.
- Identify potentially duplicated proposals.
- Estimate public works costs.
- Calculate quadratic funding allocations.
- Monitor construction telemetry through gRPC.
- Detect anomalies using Machine Learning.
- Enforce municipal budget constraints.
- Require authenticated human approval.
- Persist agent states and telemetry evaluations.
- Explore privacy-preserving voting and blockchain settlement.

## 4. Team Responsibilities

| Student | Responsibility | Integration status |
|---|---|---|
| Student 1 - Chaima Gmati | Django backend, REST, JWT, RBAC and data models | Integrated and tested |
| Student 2 - Rawen Houimli | gRPC, Protocol Buffers, telemetry simulator and ML | Integrated and tested |
| Student 3 - Melek Ferjani | LangGraph, FastMCP, Agent Skills and cross-module integration | Integrated and tested |
| Student 4 - Mootassem Jebari | Solidity, Web3 and ZK residency mechanisms | Simulation integrated |
| Student 5 - Med Khalil Jebali | GraphQL, Streamlit, SSE, n8n and Docker orchestration | Pending collective integration |

## 5. System Architecture

The target platform follows a six-layer architecture.

| Layer | Technologies |
|---|---|
| Presentation | Streamlit and interactive dashboards |
| API and Communication | Django REST, gRPC, GraphQL and SSE |
| Agentic Orchestration | LangGraph and Groq |
| Context and Skills | FastMCP and modular Python skills |
| Data and Intelligence | Django ORM, PostgreSQL, SQLite and Scikit-Learn |
| Decentralized Trust | Solidity, Web3 and cryptographic commitments |

GraphQL, the final dashboard, SSE, n8n and Docker orchestration are not yet validated in the integrated branch.

## 6. Repository Structure

```text
baladiya-trust/
|
|-- agent/
|   |-- baladiya_agent.py
|   |-- baladiya_persistence.py
|   |-- django_api_client.py
|   |-- grpc_telemetry_client.py
|   |-- baladiya_grpc_demo.py
|   |-- baladiya_django_demo.py
|   |-- baladiya_django_persistent_demo.py
|   |-- baladiya_voting_agent.py
|   |-- skills/
|   |-- README.md
|   |-- UML.md
|
|-- baladiya_trust/
|-- core/
|   |-- models.py
|   |-- serializers.py
|   |-- permissions.py
|   |-- views.py
|   |-- migrations/
|   |-- tests.py
|   |-- test_telemetry.py
|
|-- backend/tunisovereign_core/
|   |-- baladiya_ml.py
|
|-- grpc_service/
|-- protos/
|-- simulator/
|-- mcp_server/
|-- contracts/
|-- dashboard/
|-- docs/
|-- tests/
|-- AGENTS.md
|-- manage.py
|-- requirements.txt
|-- Dockerfile
|-- docker-compose.yml
```

Some original starter-template components remain in the repository. The active integrated Django backend uses the root manage.py and the core application.

## 7. Installation

Python 3.12 or later is required by Django 6.

The integrated project was tested locally on Windows with Python 3.14.7.

From the repository root, using PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

Validated gRPC dependencies:

| Dependency | Version |
|---|---|
| grpcio | 1.86.0 |
| grpcio-tools | 1.86.0 |
| protobuf | 7.36.2 |

## 8. Environment Configuration

| Variable | Purpose |
|---|---|
| DJANGO_SECRET_KEY | Django and JWT signing secret |
| DJANGO_DEBUG | Development or production mode |
| POSTGRES_HOST | Enable Django PostgreSQL storage |
| POSTGRES_DB | PostgreSQL database name |
| POSTGRES_USER | PostgreSQL username |
| POSTGRES_PASSWORD | PostgreSQL password |
| POSTGRES_PORT | PostgreSQL port |
| GROQ_API_KEY | LLM and speech-to-text access |
| DJANGO_API_URL | Django REST API base URL |
| DJANGO_AGENT_USERNAME | Authenticated agent service account |
| DJANGO_AGENT_PASSWORD | Agent service account password |
| BALADIYA_DATA_MODE | SIMULATED or DJANGO |
| BALADIYA_FISCAL_YEAR | Fiscal year used in Django mode |
| BALADIYA_TELEMETRY_STORE | MEMORY or DJANGO |
| BALADIYA_HMAC_KEY | Telemetry packet signing key |
| GRPC_TARGET | gRPC endpoint |
| GRPC_PORT | gRPC server listening port |

Never commit real credentials, API keys or production secrets.

The production Django configuration requires an externally supplied secret containing at least 32 bytes.

The public development-only default must not be used in production.

## 9. Django Backend

The Django backend manages:

- Stakeholder users.
- Municipalities.
- Municipal budgets.
- Citizen proposals.
- Votes and contributions.
- Public works projects.
- Project milestones.
- Agent workflow results.
- Construction telemetry and ML evaluations.

### Local initialization

```powershell
Remove-Item Env:POSTGRES_HOST -ErrorAction SilentlyContinue
python manage.py migrate
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Without POSTGRES_HOST, Django uses SQLite.

For PostgreSQL, configure the database connection variables before running migrations.

### REST API

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/auth/register/ | Public |
| POST | /api/auth/login/ | Public |
| POST | /api/auth/refresh/ | Public |
| GET | /api/v1/municipalities/ | Authenticated |
| POST | /api/v1/municipalities/ | National administrator |
| POST | /api/v1/proposals/ | Citizen |
| PATCH | /api/v1/proposals/{id}/ | Auditor or administrator |
| POST | /api/v1/votes/ | Citizen |
| POST | /api/v1/projects/ | Auditor or administrator |
| GET | /api/v1/agent-results/ | Authorized roles |
| POST | /api/v1/agent-results/ | Agent service |
| POST | /api/v1/agent-results/{id}/decide/ | Auditor or administrator |

### Role-Based Access Control

Four roles are implemented:

- COOP_MEMBER
- REGIONAL_AUDITOR
- NATIONAL_ADMIN
- AGENT_SERVICE

JWT authentication protects the REST API.

## 10. gRPC Communication

The construction telemetry service uses Protocol Buffers and two RPC methods.

| RPC | Communication pattern |
|---|---|
| StreamTelemetry | Client streaming |
| EvaluateChantier | Unary |

The simulator generates GPS coordinates, construction progress, budget disbursement and daily expenditure.

### Generate Protocol Buffer stubs

Generated stubs are already included in the repository.

To regenerate them:

```powershell
python -m grpc_tools.protoc -I./protos --python_out=./grpc_service --grpc_python_out=./grpc_service ./protos/baladiya.proto
```

### Start the server

```powershell
python grpc_service/baladiya_server.py
```

### Run the client in another terminal

```powershell
python grpc_service/baladiya_client.py
```

The default gRPC port is 50051.

## 11. Telemetry Simulator

The simulator generates:

- 18 construction projects.
- 6 Tunisian governorates.
- 60 days of observations.
- 1080 telemetry readings.
- Reproducible synthetic anomalies.

Run:

```powershell
python simulator/baladiya_simulator.py
```

The supported anomaly categories include:

| Anomaly | Description |
|---|---|
| RETARD_TRANCHE | Budget disbursement exceeds progress by more than 20 percentage points |
| GPS_HORS_SITE | Inspection coordinates outside the expected construction site |
| PIC_DEPENSES | Abnormally high daily expenditure |

Telemetry is synthetic and must not be interpreted as official municipal data.

## 12. Machine Learning

The ML module combines:

- Isolation Forest.
- Rolling statistical Z-Score.
- Geographic distance calculation.
- Construction progress forecasting.
- Anomaly classification.

### Evaluation Results

The following results are reported in the Student 2 evaluation using training seed 42 and test seed 7 on 1080 synthetic readings.

| Method | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Isolation Forest | 0.808 | 0.894 | 0.848 |
| Rolling Z-Score | 0.455 | 0.213 | 0.290 |
| Hybrid IF or Z-Score | 0.656 | 0.894 | 0.757 |
| Business rules | 1.000 | 0.872 | 0.932 |

Isolation Forest achieves the best reported F1-score among the evaluated ML/statistical approaches.

The business-rule baseline achieves a higher F1-score on the synthetic dataset, whose anomalies are generated using known rules.

Reported Isolation Forest recall by anomaly category:

| Category | Recall |
|---|---:|
| GPS_HORS_SITE | 1.000 |
| PIC_DEPENSES | 0.688 |
| RETARD_TRANCHE | 1.000 |

To reproduce the ML evaluation:

```powershell
python backend/tunisovereign_core/baladiya_ml.py
```

To run the protocol benchmark:

```powershell
python grpc_service/benchmark_rest_vs_grpc.py
```

## 13. Stateful LangGraph Agent

The main agent is implemented as a cyclic LangGraph StateGraph.

Its ten nodes are:

1. Intake.
2. Proposal analysis.
3. Semantic deduplication.
4. Anomaly detection.
5. Municipal budget retrieval.
6. Cost estimation.
7. Quadratic funding.
8. Policy gate.
9. Self-correction.
10. Human approval.

Conditional routing allows the agent to stop when an anomaly, duplicate proposal or invalid financial condition requires human intervention.

The self-correction loop recalculates invalid funding recommendations within bounded correction attempts.

The agent supports PostgreSQL checkpointing and authenticated human approval through Django REST.

## 14. FastMCP Server

The BaladiyaTreasuryMCP server exposes seven tools.

| Tool | Purpose |
|---|---|
| get_municipal_budget | Retrieve budget information |
| analyze_citizen_proposal | Understand citizen requests |
| calculate_quadratic_funding | Calculate funding allocations |
| estimate_project_cost | Estimate construction costs |
| compare_citizen_proposals | Identify potential duplicates |
| detect_project_anomaly | Evaluate construction anomalies |
| simulate_residency_vote | Demonstrate residency voting |

Resources:

- baladiya://municipality/{municipality}/budget-policy
- baladiya://public-works/unit-costs

Prompt:

- municipal_auditor_prompt

The agent calls the MCP server through the official Python MCP SDK using stdio transport.

## 15. Modular Agent Skills

Three documented domain Agent Skills are provided:

| Skill | Purpose |
|---|---|
| DarjaProposalClustererSkill | Darja proposal understanding and clustering |
| QuadraticFundingMathSkill | Participatory funding calculations |
| ZKSoulboundResidencyVoterSkill | Demonstration of residency-based voting |

Additional reusable components provide semantic deduplication, project cost estimation and voice transcription.

Progressive Context Loading uses AGENTS.md and individual SKILL.md files to load relevant skill instructions.

Groq is used for LLM-based interpretation and Whisper transcription. Proposal analysis supports a keyword fallback when LLM inference is unavailable.

## 16. Quadratic Funding

The quadratic funding mechanism rewards broad citizen participation.

Quadratic funding formula:

```text
QF = (sum of square roots of individual contributions)^2

Requested municipal matching = QF - citizen contributions
```

Example:

| Contributor | Contribution |
|---|---:|
| Citizen 1 | 1000 TND |
| Citizen 2 | 1000 TND |
| Citizen 3 | 1000 TND |

The theoretical quadratic funding amount is 9000 TND, including 6000 TND of requested municipal matching.

For a project estimated at 4500 TND, the policy gate limits the municipal matching recommendation to 1500 TND, assuming sufficient available budget.

Final proposed funding: 4500 TND.

These calculations do not execute financial transfers.

## 17. Django and Agent Integration

The agent supports two data modes:

| Mode | Description |
|---|---|
| SIMULATED | Local demonstration budgets and contributions |
| DJANGO | Authenticated REST access to persisted municipal data |

In Django mode, the MCP server verifies proposal identity, municipality ownership and citizen contributions before computing funding.

The agent can publish workflow results through REST and wait for an authenticated auditor decision.

The PostgreSQL checkpoint implementation allows an interrupted workflow to resume in another process.

Detailed instructions are available in agent/README.md.

## 18. Real gRPC and Agent Integration

FastMCP supports two anomaly evaluation modes:

| Mode | Description |
|---|---|
| DIRECT | Direct Python ML evaluation |
| GRPC | Remote evaluation through the gRPC server |

The integrated demonstration executes the following path:

```text
Synthetic telemetry
    -> gRPC StreamTelemetry
    -> Isolation Forest
    -> gRPC EvaluateChantier
    -> FastMCP
    -> LangGraph
    -> Human review when an anomaly is detected
```

With the gRPC server running:

```powershell
$env:BALADIYA_DATA_MODE = "SIMULATED"
python -m agent.baladiya_grpc_demo
```

Validated demonstration:

| Metric | Result |
|---|---|
| Construction project | TUN-ECL-001 |
| Construction progress | 20% |
| Disbursed budget | 60% |
| Progress gap | 40 percentage points |
| Anomaly | RETARD_TRANCHE |
| Severity | CRITICAL |
| Evaluation source | GRPC_TELEMETRY |
| Agent decision | REQUIRES_REVIEW |

The communication uses real local gRPC calls with simulated telemetry.

## 19. Persistent Telemetry Storage

The gRPC server supports two storage modes:

- MEMORY: latest evaluations stored in process memory.
- DJANGO: telemetry and evaluations persisted using the Django ORM.

The ChantierTelemetryReading model stores:

- Construction identifiers and governorates.
- GPS and financial telemetry.
- ML anomaly reports.
- Anomaly type and severity.
- Data provenance.
- Reception timestamp.

### Start persistent telemetry mode

First apply Django migrations.

```powershell
python manage.py migrate
```

Then, in a separate terminal:

```powershell
$env:DJANGO_SETTINGS_MODULE = "baladiya_trust.settings"
$env:BALADIYA_TELEMETRY_STORE = "DJANGO"
python grpc_service/baladiya_server.py
```

Run the agent demonstration from another terminal.

To inspect persisted readings:

```powershell
python manage.py shell -c "from core.models import ChantierTelemetryReading as T; print(T.objects.count()); print(T.objects.values().first())"
```

After restarting the gRPC server, existing evaluations can be retrieved without sending new telemetry:

```powershell
python -c "from agent.grpc_telemetry_client import evaluate_chantier; print(evaluate_chantier('TUN-ECL-001'))"
```

Restart recovery was successfully validated using SQLite.

PostgreSQL telemetry persistence remains to be validated separately.

## 20. Blockchain and Zero-Knowledge Layer

The repository includes:

- Solidity smart contract.
- Web3 Python client.
- Residency voting skill.
- Dedicated LangGraph voting workflow.
- Blockchain simulation tests.

Run the blockchain tests using the local simulation configuration described below.

The validated voting workflow is a local cryptographic simulation.

Actual on-chain deployment, zero-knowledge proof verification, persistent duplicate-vote prevention and real settlement are not validated in the current integration.

## 21. Testing and Quality Assurance

### Django tests

```powershell
Remove-Item Env:POSTGRES_HOST -ErrorAction SilentlyContinue
python manage.py test core -v 2
```

### Collective Pytest suite

```powershell
$env:BALADIYA_DATA_MODE = "SIMULATED"
$env:BALADIYA_TELEMETRY_STORE = "MEMORY"

python -c "import pytest; import contracts.web3_zk_client as zk; zk.WEB3_AVAILABLE = False; raise SystemExit(pytest.main(['tests/', '-q', '-s']))"
```

The PostgreSQL checkpoint integration test requires a configured local PostgreSQL database and its credentials. See agent/README.md for setup.

### Recorded validation results

| Test category | Passed |
|---|---:|
| Agent and previous integrations | 115 |
| gRPC and Machine Learning | 11 |
| gRPC and FastMCP integration | 5 |
| Django REST and authentication | 22 |
| Django telemetry persistence | 4 |
| Total | 157 |

The 157 passing tests were recorded across two separate suites: 131 Pytest tests and 26 Django tests.

The 26 Django tests were subsequently reconfirmed after the JWT configuration correction.

These results do not constitute full validation of the final five-student platform.

## 22. Protocol Comparison

| Criterion | REST | gRPC | GraphQL |
|---|---|---|---|
| Data format | JSON | Protocol Buffers | Usually JSON |
| Transport | HTTP | HTTP/2 | Usually HTTP |
| API contract | Endpoints and serializers | .proto definitions | Typed schema |
| Communication | Request-response | Unary and streaming | Queries and mutations |
| Main project usage | Proposals, authentication and budgets | Construction telemetry | Dashboard-oriented data queries |
| Integration status | Validated | Validated | Pending |

MCP complements these protocols by exposing tools, resources and prompts to the AI agent.

## 23. Security and Limitations

Implemented security mechanisms include:

- JWT authentication.
- Role-based API permissions.
- Telemetry HMAC signature verification.
- Budget validation.
- Human approval before funding decisions.
- External production secret configuration.

Current limitations:

- Synthetic telemetry and simulated unit costs.
- Local gRPC channels without TLS.
- Existing HMAC signatures do not cover every telemetry field, including GPS coordinates.
- Telemetry identifiers are not yet linked to Django PublicWorkProject records.
- No verified atomic reservation or transfer of municipal funds.
- Blockchain and ZK voting demonstrated in simulation.
- Full geographic object-level authorization is not validated.
- PostgreSQL checkpointing validated, but PostgreSQL telemetry storage still requires testing.
- Final GraphQL, dashboard, SSE, n8n and Docker integration pending.

This repository is an academic prototype and is not production-ready.

## 24. Documentation

Additional technical documentation:

- agent/README.md: AI agent setup and implementation.
- agent/UML.md: Agent class, sequence, activity and component diagrams.
- docs/UML.md: Original Django backend UML documentation.
- docs/ORAL_QA.md: Backend oral defense preparation.
- README_ETUDIANT2.md: Original gRPC and ML documentation.

The collective README describes the updated telemetry persistence implementation and supersedes the old telemetry integration instructions in README_ETUDIANT2.md.

## 25. Git Workflow

Individual development branches:

- feature/backend-auth
- feature/grpc-ml
- feature/ai-agent-mcp
- feature/blockchain-zk

Collective integration branch:

- integration/baladiya-trust

The original individual branches preserve the history and contributions of each student.

## 26. Remaining Collective Integration

The following components are reserved for Student 5:

- Strawberry GraphQL schema.
- Streamlit command center.
- Real-time SSE integration.
- n8n workflow automation.
- Docker and Docker Compose orchestration.

These components must be integrated and tested before the final platform can be declared complete.

Real blockchain settlement also requires validation.

## 27. Conclusion

Baladiya-Trust demonstrates how multi-protocol communication, stateful AI agents, Machine Learning and participatory funding mechanisms can support transparent municipal governance.

The integrated prototype validates authenticated financial recommendations, anomaly detection, persistent agent checkpoints and persistent construction monitoring.

Its final objective is to provide an extensible foundation for trustworthy, human-supervised and transparent municipal public works management.

---

Academic Project - DS2 2026-2027

Track 4 - Baladiya-Trust

ISG Tunis
## Blockchain Settlement Integration - Student 3 & Student 4

The LangGraph workflow includes an optional eleventh node:
`blockchain_settlement`.

After authenticated human approval, the agent invokes
`ZKContractSettlementSkill` to anchor the approved municipal
funding commitment on a local Foundry Anvil blockchain.

### Validated integration

- Solidity compiler: 0.8.20
- Local Anvil chain ID: 31337
- Authenticated Django REST approval
- PostgreSQL checkpoint restoration
- On-chain settlement transaction
- Independent blockchain receipt verification by Django
- Persistent tx_hash and zk_receipt fields
- Idempotent REST receipt registration
- Existing receipt recovery without a new transaction

### Demonstration results

| Metric | Result |
|---|---|
| Governorate | Kasserine |
| Citizen contributions | 3000 TND |
| Municipal matching | 1500 TND |
| Total funding | 4500 TND |
| Available budget | 50000 TND |
| Blockchain mode | ON_CHAIN_ANVIL |
| Block number | 2 |
| Receipt verified | True |
| Real funds transferred | False |

### Limitations

- Local test blockchain only.
- Salted SHA-256 commitment, not a full cryptographic ZK proof.
- Citizen residency verification remains simulated.
- Construction telemetry was not provided in the settlement demonstration.
- Full protection against concurrent or cross-thread duplicate settlements
  is not guaranteed.
- Blockchain settlement is disabled by default.
- Automatic receipt registration is implemented; receipt recovery
  and manual REST registration have been exercised.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
