
# Baladiya-Trust — AI Agent & MCP Architecture

## 1. Project Overview

- Project: TuniSovereign-AI
- Track 4: Baladiya-Trust
- Module: SOA - DS2
- Responsibility: AI Agent, MCP and Agent Skills

Baladiya-Trust is a participatory municipal budgeting
system designed to process citizen proposals in
Tunisian Darja, estimate public works costs,
calculate fair municipal funding allocations
and detect construction project anomalies.

## 2. Implemented Features

- Tunisian Darja, Arabizi, Arabic and French analysis.
- Semantic classification using Groq LLM.
- Deterministic keyword-based fallback.
- Voice transcription using Whisper.
- Semantic duplicate detection.
- Public works cost estimation.
- Single-project and multi-project Quadratic Funding.
- Custom FastMCP server with six tools.
- Stateful and cyclic LangGraph orchestration.
- Conditional workflow routing.
- Automatic financial self-correction.
- Human-in-the-Loop approval and rejection.
- Persistent PostgreSQL checkpointing.
- Progressive Context Loading using AGENTS.md
  and SKILL.md files.
- Machine Learning integration with Student 2.
- Construction project anomaly detection.
- Conditional funding interruption when anomalies
  or ML service errors are detected.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| LangGraph | Stateful agent orchestration |
| FastMCP | Business tools and resources |
| Groq GPT OSS 120B | Semantic Darja analysis |
| Whisper Large V3 | Voice transcription |
| PostgreSQL | Persistent checkpoints |
| Psycopg | PostgreSQL connectivity |
| Scikit-learn | Isolation Forest anomaly detection |
| NumPy | Numerical processing |
| Pandas | Telemetry data processing |
| Pytest | Automated testing |
| Git / GitHub | Version control |

## 4. Agent Architecture

```mermaid
flowchart TD
    A([START]) --> B[Intake]
    B --> C[Darja Analysis]
    C --> D[Deduplication]
    D --> E{Review required?}
    E -->|Yes| R[Requires Review]
    E -->|No| ML[Anomaly Detection]
    ML --> Q{ML verification}
    Q -->|Anomaly or error| R
    Q -->|No anomaly or no telemetry| F[Municipal Budget]
    F --> G[Cost Estimation]
    G --> H[Quadratic Funding]
    H --> I{Policy Gate}
    I -->|Correctable violation| J[Self-Correction]
    J --> I
    I -->|Non-correctable violation| R
    I -->|Compliant| K[Human Approval]
    K -->|Approve| L[HUMAN_APPROVED]
    K -->|Reject| M[HUMAN_REJECTED]
    R --> N([END])
    L --> N
    M --> N
```

The workflow is implemented using LangGraph StateGraph.

The agent contains ten processing nodes.

The Policy Gate and Self-Correction nodes form a
bounded cyclic workflow with a maximum of two
automatic correction attempts.

The Anomaly Detection node integrates the Machine
Learning module developed by Student 2.

## 5. Agent Skills

### DarjaProposalClustererSkill

Classifies citizen proposals into:

- ROADS
- LIGHTING
- WASTE
- EDUCATION
- OTHER

Uses Groq for semantic understanding and a
keyword-based fallback when semantic analysis fails.

### QuadraticFundingMathSkill

Calculates municipal matching allocations based
on citizen contributions.

Formula:

    QF = (sum(sqrt(contribution_i))) ** 2

    Matching = max(0, QF - total_contributions)

Supports budget-constrained allocation across
multiple projects.

### Supporting Components

- ProposalDeduplicator
- ProjectCostEstimator
- VoiceTranscriber
- SkillContextLoader

The ZKSoulboundResidencyVoterSkill belongs to the
residency verification and blockchain integration
module and remains to be integrated.

## 6. Custom FastMCP Server

Server name: BaladiyaTreasuryMCP

Transport: stdio

### Resources

- baladiya://municipality/{municipality}/budget-policy
- baladiya://public-works/unit-costs

### Tools

- get_municipal_budget
- analyze_citizen_proposal
- calculate_quadratic_funding
- estimate_project_cost
- compare_citizen_proposals
- detect_project_anomaly

### Prompt

- municipal_auditor_prompt

LangGraph communicates with FastMCP through a real
MCP client session using a separate server process.

The detect_project_anomaly tool connects the
agent to the Machine Learning module developed
by Student 2.

## 7. Progressive Context Loading

Three levels of context are implemented:

1. Global instructions from AGENTS.md.
2. Skill discovery using names and descriptions.
3. On-demand activation of detailed SKILL.md files.

The Darja skill injects global instructions and
its specialized context into the Groq system prompt.

Quadratic Funding remains deterministic and does
not depend on LLM-generated financial calculations.

The context_trace field records activated contexts.

## 8. Human-in-the-Loop

The agent uses LangGraph interrupt() to suspend
execution before simulated funding approval.

The reviewer may approve or reject the allocation.

Execution resumes using Command(resume=...).

Possible final statuses:

- HUMAN_APPROVED
- HUMAN_REJECTED
- REQUIRES_REVIEW

Human approval validates a simulation only.
No real public funds are released.

Potential duplicates, detected anomalies and ML
service errors stop the workflow with the
REQUIRES_REVIEW status.

These cases require external human review and
do not currently use a resumable approval interrupt.

## 9. Installation

Execute commands from the project root.

Create a virtual environment:

    python -m venv .venv

Activate it on Windows PowerShell:

    .\.venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

Check dependencies:

    python -m pip check

Configure GROQ_API_KEY in the environment using
a secure method before running semantic or voice
analysis.

Never commit API keys or database passwords.

## 10. Run the Agent

    python -m agent.baladiya_agent

The demonstration processes a road repair proposal,
calculates funding, corrects excessive municipal
matching and requests human approval.

Enter yes or no when prompted.

When no construction telemetry is provided,
the anomaly detection step is marked NOT_CHECKED
and the funding workflow continues.

## 11. PostgreSQL Persistence

Local development configuration:

- Host: localhost
- Port: 5432
- Database: baladiya_checkpoints
- User: baladiya_agent

Create the database and its dedicated login role
before running the following commands.

Initialize the checkpoint tables:

    python -m agent.baladiya_persistence

Start a persistent workflow:

    python -m agent.baladiya_persistent_demo start demo-001

Resume the workflow in a new Python process:

    python -m agent.baladiya_persistent_demo resume demo-001

Use the same thread ID to restore the saved state.

Use a new thread ID for each new demonstration.

Database passwords are requested interactively.

## 12. Demonstration Scenario

Municipality: Kasserine

Citizen proposal:

    Fama barcha 7ofrat fel kayes fi houmti

Project category: ROADS

| Indicator | Initial | Corrected |
|---|---:|---:|
| Project cost | 4500 TND | 4500 TND |
| Citizen contributions | 3000 TND | 3000 TND |
| Municipal matching | 6000 TND | 1500 TND |
| Total funding | 9000 TND | 4500 TND |
| Remaining municipal budget | 44000 TND | 48500 TND |

The agent detects overfunding and corrects the
municipal allocation in one iteration.

## 13. Automated Testing

Run the standard test suite:

    python -m pytest tests/ -v

Enable the optional PostgreSQL integration test
in Windows PowerShell:

    $env:BALADIYA_TEST_POSTGRES = "1"

Run the complete suite:

    python -m pytest tests/ -v -s

### Validated Results

| Component | Passed Tests |
|---|---:|
| Darja Proposal Clusterer | 15 |
| Quadratic Funding | 13 |
| Proposal Deduplication | 10 |
| Project Cost Estimation | 10 |
| Voice Transcription | 8 |
| FastMCP | 8 |
| LangGraph | 12 |
| ML Conditional Workflow | 5 |
| PostgreSQL Persistence | 1 |
| Skill Context Loader | 5 |
| TOTAL | 87 |

The test suite includes unit tests, mocked LLM calls,
real MCP communication, conditional ML routing
and PostgreSQL integration.

Without the optional PostgreSQL test, the expected
result is 86 passed and 1 skipped.

With PostgreSQL testing enabled, the validated
result is 87 passed.

## 14. Security and Transparency

- API keys and passwords are not hardcoded.
- Personal audio recordings must not be committed.
- Citizen input is treated as data, not instructions.
- Uncertain duplicates require human review.
- Financial self-correction is deterministic.
- Original funding calculations are preserved.
- Real fund transfers are disabled.
- Detected ML anomalies block the funding workflow.
- ML service errors require human review.
- Missing telemetry is explicitly reported as NOT_CHECKED.

## 15. Machine Learning Integration — Student 2

The LangGraph agent integrates the anomaly detection
module developed by Student 2.

### Source Components

    backend/tunisovereign_core/baladiya_ml.py
    simulator/baladiya_simulator.py

### Algorithms

- Isolation Forest.
- Rolling Z-Score.
- Construction progress forecasting.

### Integration Architecture

    LangGraph
        |
        v
    FastMCP Client
        |
        v
    detect_project_anomaly
        |
        v
    Student 2 ML Module
        |
        v
    Anomaly Report
        |
        v
    Conditional Workflow Routing

The original Machine Learning algorithm developed
by Student 2 has been preserved.

### Input Parameters

| Parameter | Type | Description |
|---|---|---|
| chantier_code | str | Construction site identifier |
| latitude | float | GPS latitude |
| longitude | float | GPS longitude |
| avancement_pct | float | Construction progress percentage |
| budget_verse_pct | float | Disbursed budget percentage |
| depense_jour_tnd | float | Daily expenditure in TND |

### Output Parameters

| Parameter | Description |
|---|---|
| chantier_code | Construction site identifier |
| is_anomaly | Anomaly detection result |
| anomaly_type | Detected anomaly category |
| severity | Anomaly severity |
| anomaly_score | Isolation Forest score |
| ecart_avancement | Difference between budget and progress |
| distance_km | GPS distance |
| depense_ratio | Expenditure ratio |
| zscore_depense | Expenditure Z-Score |
| avancement_prevu_7j | Seven-day progress forecast |

The LangGraph anomaly_report field exposes these
results for future dashboard integration.

### Conditional Routing

| Scenario | Report Status | Decision |
|---|---|---|
| No telemetry | NOT_CHECKED | Continue |
| No anomaly | NO_ANOMALY_DETECTED | Continue |
| Anomaly detected | ANOMALY_DETECTED | Stop |
| ML service failure | ERROR | Stop |
| Invalid ML response | ERROR | Stop |

Blocked workflows return the REQUIRES_REVIEW
status before executing funding calculations.

### Windows Compatibility

The ML module is imported before the FastMCP
server starts to avoid the blocking behavior
observed during scientific library imports
inside MCP tool execution on Windows.

### Demonstration

Run:

    python -m agent.baladiya_ml_demo

Simulated construction telemetry:

| Indicator | Value |
|---|---|
| Construction site | TUN-ECL-001 |
| Latitude | 36.80 |
| Longitude | 10.18 |
| Construction progress | 20% |
| Disbursed budget | 60% |
| Daily expenditure | 3000 TND |
| Budget-progress difference | 40 percentage points |

Expected detection result:

    is_anomaly: True
    anomaly_type: RETARD_TRANCHE
    severity: CRITICAL
    status: ANOMALY_DETECTED

Final agent status:

    REQUIRES_REVIEW

The agent stops the workflow before calculating
municipal funding.

### Validation

- Independent execution of the ML module.
- Direct execution of the FastMCP anomaly tool.
- Real MCP client-server communication.
- LangGraph conditional anomaly routing.
- Five additional automated tests.
- End-to-end simulated ML demonstration.
- Complete test suite: 87 passed.

## 16. Dashboard Integration — Student 5

The main Python entry point is:

    from agent.baladiya_agent import build_baladiya_agent

The agent exposes structured workflow results:

- parsed_proposal
- deduplication_report
- anomaly_report
- municipal_policy
- cost_estimation
- original_funding_result
- funding_result
- policy_report
- human_decision
- context_trace
- skills_trace
- status
- final_explanation

These fields can be used by the dashboard to
display proposal categories, anomaly alerts,
financial indicators, execution traces and
human approval decisions.

The dashboard must support the LangGraph
interrupt/resume mechanism using the same thread ID.

GraphQL endpoints and dashboard integration
remain collective integration tasks.

## 17. Current Limitations and Integration

Municipal budgets, unit costs, demonstration
contributions and ML telemetry are simulated.

The current LangGraph financial correction handles
one project at a time.

The anomaly detection module has been integrated
and tested on simulated construction telemetry.

Persistent inspection history, telemetry-to-project
association and retrieval of real telemetry
remain to be implemented.

The current MCP client starts a separate server
process for each tool call. Consequently, ML
in-memory history is not guaranteed to persist
between calls.

The following collective integrations remain required:

- Django REST API and database integration.
- Authenticated municipal reviewer roles.
- Real municipal budgets and citizen contributions.
- Real gRPC telemetry retrieval.
- Persistent ML inspection history.
- ZK residency verification.
- Third Agent Skill integration.
- Blockchain commitments.
- Dashboard and GraphQL integration.
- WebSockets or SSE event integration.
- n8n automation.
- Complete Docker deployment.

These modules must be connected and tested before
claiming full end-to-end system validation.