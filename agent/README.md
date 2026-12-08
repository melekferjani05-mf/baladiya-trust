
# Baladiya-Trust — Agentic AI & MCP Module

## TuniSovereign-AI — Track 4

**Project:** Participatory Municipal Budgeting, Quadratic Funding & Geo-Verified Public Works Engine

**Student:** Melek Ferjani  
**Class:** 3BI2  
**Role:** Student 3 — Agentic AI, LangGraph, MCP & Agent Skills  
**Institution:** Higher Institute of Management of Tunis  
**Academic Year:** 2026–2027  
**Branch:** feature/ai-agent-mcp

---

## 1. Project Overview

Baladiya-Trust is an intelligent municipal budgeting platform designed to improve citizen participation, transparency and public infrastructure management in Tunisia.

The AI agent processes citizen proposals expressed in Tunisian Darja, analyzes their meaning, detects potential duplicates, estimates public works costs and calculates municipal funding allocations using Quadratic Funding.

The system combines deterministic financial calculations, semantic artificial intelligence, machine learning, human supervision and persistent workflow orchestration.

---

## 2. Student 3 Responsibilities

- Design and implementation of the LangGraph agent.
- Development of the BaladiyaTreasuryMCP server.
- Integration of Groq LLM and Whisper.
- Implementation of specialized Agent Skills.
- Progressive Context Loading.
- Semantic proposal classification and deduplication.
- Quadratic Funding calculations.
- Financial policy validation and self-correction.
- Human-in-the-Loop approval.
- PostgreSQL checkpoint persistence.
- Integration with Django REST APIs.
- Integration with the Machine Learning module.
- Integration of the simulated ZK residency voting skill.
- Automated testing and technical documentation.

---

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| LangGraph | Stateful and cyclic workflow orchestration |
| FastMCP | Custom MCP tools and resources |
| Groq GPT OSS 120B | Semantic Darja analysis |
| Whisper Large V3 | Audio transcription |
| PostgreSQL | Persistent LangGraph checkpoints |
| Psycopg | PostgreSQL connectivity |
| Django | Business data management |
| Django REST Framework | REST API integration |
| SimpleJWT | JWT authentication |
| Scikit-learn | Machine Learning anomaly detection |
| NumPy | Numerical processing |
| Pandas | Telemetry processing |
| Pytest | Automated testing |
| Git and GitHub | Version control |

---

## 4. System Architecture

```mermaid
flowchart TD
    Citizen[Citizen Proposal: Darja or Audio]
    Agent[LangGraph Agent]
    MCP[BaladiyaTreasuryMCP]
    Skills[Agent Skills]
    Groq[Groq LLM]
    Whisper[Whisper]
    ML[Machine Learning Module]
    ZK[Simulated ZK Residency Verification]
    Client[Django REST Client]
    Django[Django REST API]
    DB[(Business Database)]
    PG[(PostgreSQL Checkpoints)]
    Auditor[Authenticated Municipal Auditor]

    Citizen --> Agent
    Agent --> Whisper
    Agent <--> MCP
    Agent <--> PG
    MCP --> Skills
    Skills --> Groq
    MCP --> ML
    MCP --> ZK
    MCP <--> Client
    Agent <--> Client
    Client <--> Django
    Django <--> DB
    Auditor <--> Django
```

The agent communicates with FastMCP through the MCP protocol using a separate server process.

The Django REST client provides authenticated access to municipal business data.

PostgreSQL stores the execution state of the LangGraph workflow, independently of the Django business database.

---

## 5. LangGraph Agent Workflow

The financial workflow contains ten processing nodes.

```mermaid
flowchart TD
    A([START]) --> B[Intake]
    B --> C[Darja Semantic Analysis]
    C --> D[Deduplication]
    D --> E{Review Required?}
    E -->|Yes| R[REQUIRES_REVIEW]
    E -->|No| ML[Anomaly Detection]
    ML --> F{Anomaly or Error?}
    F -->|Yes| R
    F -->|No or No Telemetry| G[Municipal Budget]
    G --> H[Cost Estimation]
    H --> I[Quadratic Funding]
    I --> J{Policy Gate}
    J -->|Correctable Violation| K[Self-Correction]
    K --> J
    J -->|Non-correctable Violation| R
    J -->|Compliant| L[Human Approval]
    L -->|Approved| M[HUMAN_APPROVED]
    L -->|Rejected| N[HUMAN_REJECTED]
    M --> Z([END])
    N --> Z
    R --> Z
```

The Policy Gate and Self-Correction nodes form a bounded cyclic workflow.

A maximum of two automatic correction attempts is allowed.

Potential duplicate proposals, detected anomalies and certain processing errors require human review.

---

## 6. Agent Skills

### 6.1 DarjaProposalClustererSkill

This skill analyzes citizen proposals expressed in Tunisian Darja, Arabizi, Arabic or French.

Supported categories:

- ROADS
- LIGHTING
- WASTE
- EDUCATION
- OTHER

The semantic analysis uses Groq LLM.

A deterministic keyword-based fallback is available when the semantic service is unavailable.

Example:

    Input:
    El kayes fih barcha 7ofra w lezem yetssalla7

    Output:
    Category: ROADS
    Municipality: Kasserine

The semantic output includes the original text, category, French summary, intent, analysis method and fallback status.

### 6.2 QuadraticFundingMathSkill

This skill calculates municipal matching allocations based on citizen contributions.

The calculations are deterministic and do not depend on LLM-generated financial decisions.

Formula:

    Quadratic Funding = (sum(sqrt(contribution_i))) ** 2

    Requested Matching =
        max(0, Quadratic Funding - Total Contributions)

The skill supports:

- Single-project funding.
- Multi-project funding.
- Budget-constrained allocation.
- Calculation of available and remaining funds.
- Validation of contribution amounts.

The Django REST client aggregates contributions by citizen before calculating Quadratic Funding.

This prevents multiple contributions from the same citizen from artificially increasing the number of contributors.

### 6.3 ZKSoulboundResidencyVoterSkill

This skill integrates the residency verification module developed by Student 4.

The dedicated voting workflow:

- Receives a demonstration citizen identifier.
- Activates the residency voting skill context.
- Checks the supplied residency verification status.
- Returns a simulated eligibility decision.

```mermaid
flowchart TD
    A([START]) --> B[Voting Intake]
    B --> C[Activate Residency Skill]
    C --> D[FastMCP Residency Verification]
    D --> E{Eligible?}
    E -->|Yes| F[SIMULATED_VOTE_ACCEPTED]
    E -->|No| G[RESIDENCY_REJECTED]
    D -->|Error| H[REQUIRES_REVIEW]
    F --> Z([END])
    G --> Z
    H --> Z
```

The current integration explicitly uses local simulation.

It does not constitute a complete cryptographic zero-knowledge proof verification or a real blockchain vote.

Persistent duplicate-vote protection is not guaranteed by this simulated workflow.

---

## 7. Progressive Context Loading

The agent implements three levels of context loading.

### Level 1 — Global Context

The AGENTS.md file contains global instructions and agent behavior rules.

### Level 2 — Skill Discovery

The SkillContextLoader discovers available skills using their names and descriptions.

### Level 3 — On-Demand Activation

Detailed instructions are loaded only when the corresponding skill is required.

Skill directories:

    agent/skills/darja-proposal-clusterer/SKILL.md
    agent/skills/quadratic-funding/SKILL.md
    agent/skills/zk-soulbound-residency-voter/SKILL.md

The context_trace field records activated contexts.

The Darja skill injects its specialized instructions and the global context into the semantic analysis prompt.

Financial calculations remain deterministic.

---

## 8. Custom FastMCP Server

Server name:

    BaladiyaTreasuryMCP

Transport:

    stdio

### MCP Tools

| Tool | Description |
|---|---|
| get_municipal_budget | Retrieve municipal budget information |
| analyze_citizen_proposal | Analyze a proposal in Tunisian Darja |
| calculate_quadratic_funding | Calculate municipal matching |
| estimate_project_cost | Estimate public works costs |
| compare_citizen_proposals | Detect potential duplicate proposals |
| detect_project_anomaly | Analyze construction telemetry |
| simulate_residency_vote | Simulate residency eligibility |

### MCP Resources

    baladiya://municipality/{municipality}/budget-policy

    baladiya://public-works/unit-costs

### MCP Prompt

    municipal_auditor_prompt

The prompt defines municipal auditing instructions, budget constraints, financial responsibility and mandatory human approval.

The LangGraph agent communicates with the MCP server through real MCP client-server sessions.

---

## 9. Data Modes

Two operating modes are available.

### SIMULATED Mode

Uses predefined demonstration municipal budgets and supplied contribution data.

This mode supports independent testing without a running Django server.

    BALADIYA_DATA_MODE=SIMULATED

### DJANGO Mode

Retrieves municipal budgets and verifies citizen contributions through authenticated Django REST APIs.

    BALADIYA_DATA_MODE=DJANGO
    BALADIYA_FISCAL_YEAR=2026

The resulting budget and funding data source is identified as:

    DJANGO_REST_API

If the Django API is unavailable, the MCP server reports an error instead of silently replacing the budget with simulated data.

Public works unit costs remain simulated reference costs in both modes.

---

## 10. Django REST Integration

The DjangoAPIClient provides communication between the AI agent, FastMCP and the backend developed by Student 1.

Implementation:

    agent/django_api_client.py

Main capabilities:

- JWT authentication.
- Retrieval of municipalities.
- Retrieval of municipal budgets.
- Retrieval of citizen proposals.
- Retrieval and aggregation of contributions.
- Retrieval of existing proposals for deduplication.
- Retrieval of public works projects.
- Publication of LangGraph workflow results.
- Retrieval of authenticated human decisions.

### REST Endpoints

| Method | Endpoint |
|---|---|
| POST | /api/auth/login/ |
| GET | /api/v1/municipalities/ |
| GET | /api/v1/budgets/ |
| GET | /api/v1/proposals/ |
| GET | /api/v1/proposals/{id}/ |
| GET | /api/v1/contributions/ |
| GET | /api/v1/projects/ |
| POST | /api/v1/agent-results/ |
| GET | /api/v1/agent-results/ |
| POST | /api/v1/agent-results/{id}/decide/ |

### Security Roles

| Role | Responsibility |
|---|---|
| COOP_MEMBER | Citizen participation |
| REGIONAL_AUDITOR | Municipal review and approval |
| NATIONAL_ADMIN | Administrative operations |
| AGENT_SERVICE | AI service authentication and workflow publication |

The AI agent uses an AGENT_SERVICE account.

Human decisions are recorded through Django using an authenticated auditor or administrator account.

The REST client does not store credentials in source code.

---

## 11. Machine Learning Integration

The Machine Learning module developed by Student 2 is connected to FastMCP through the detect_project_anomaly tool.

The module analyzes construction telemetry, including:

- Construction progress.
- Disbursed budget percentage.
- Daily expenditure.
- Geographic coordinates.
- Construction site identifier.

The Isolation Forest model identifies abnormal construction behavior.

When an anomaly is detected, the workflow stops before funding approval and returns:

    REQUIRES_REVIEW

When telemetry is unavailable, the anomaly report explicitly indicates:

    NOT_CHECKED

The funding workflow may continue in this demonstration mode.

The current implementation invokes the Python ML module directly. Full gRPC telemetry integration remains a collective integration task.

---

## 12. Semantic Deduplication

The ProposalDeduplicator compares a new citizen proposal with existing proposals.

The comparison considers:

- Municipality.
- Proposal category.
- Geographic location.
- Semantic content.

Incompatible categories or locations can be excluded through deterministic rules.

Groq semantic comparison is used when appropriate.

Potential duplicates and uncertain comparisons require human review.

In Django mode, existing proposals are retrieved from the backend.

The current proposal is excluded from comparison with itself.

---

## 13. Cost Estimation

The ProjectCostEstimator uses simulated reference unit prices.

| Category | Unit | Reference Cost |
|---|---|---:|
| ROADS | Square meter | 45 TND |
| LIGHTING | Streetlight | 850 TND |
| WASTE | Waste container | 250 TND |
| EDUCATION | Square meter | 120 TND |

Example:

    Road repair quantity: 100 square meters

    Estimated cost = 100 * 45

    Estimated cost = 4500 TND

These prices are demonstration values, not official municipal procurement prices.

Human review is required before any real financial commitment.

---

## 14. Policy Gate and Self-Correction

The Policy Gate validates the financial allocation.

Main checks include:

- Valid and finite financial values.
- Non-negative contribution and funding amounts.
- Consistency of funding totals.
- Compliance with the available municipal budget.
- Compliance with the estimated project cost.

Correctable violations activate the Self-Correction node.

The original funding result is preserved for traceability.

The corrected result is evaluated again by the Policy Gate.

### Validated Demonstration

| Indicator | Initial Result | Corrected Result |
|---|---:|---:|
| Available municipal budget | 50000 TND | 50000 TND |
| Citizen contributions | 3000 TND | 3000 TND |
| Municipal matching | 6000 TND | 1500 TND |
| Total funding | 9000 TND | 4500 TND |
| Estimated project cost | 4500 TND | 4500 TND |
| Projected remaining budget | 44000 TND | 48500 TND |

One automatic correction attempt was required.

Final policy status:

    POLICY_COMPLIANT

No actual budget reservation or financial transfer is performed by this workflow.

---

## 15. Human-in-the-Loop

LangGraph uses interrupt() to suspend execution before financial approval.

The workflow result is published to Django with the initial decision:

    PENDING

An authenticated municipal auditor can approve or reject the result.

Supported Django decisions:

- PENDING
- APPROVED
- REJECTED

The agent retrieves the recorded decision and resumes using Command(resume=...).

Final LangGraph statuses include:

- HUMAN_APPROVED
- HUMAN_REJECTED
- REQUIRES_REVIEW

The demonstrated approval is authenticated through Django.

It authorizes a simulated allocation only.

---

## 16. PostgreSQL Persistent Checkpoints

PostgreSQL provides persistent storage for LangGraph execution checkpoints.

Local development configuration:

    Host: localhost
    Port: 5432
    Database: baladiya_checkpoints
    User: baladiya_agent

Database passwords are requested interactively.

The checkpoint system preserves:

- Workflow thread identifier.
- Proposal data.
- Semantic analysis.
- Funding calculations.
- Policy validation.
- Correction attempts.
- Pending human approval.

The program can be stopped while the workflow is suspended.

A new Python process can restore the checkpoint using the same thread ID.

### Persistent Django Workflow

```mermaid
sequenceDiagram
    participant A as LangGraph Agent
    participant M as FastMCP
    participant D as Django REST API
    participant P as PostgreSQL
    participant H as Municipal Auditor

    A->>D: Retrieve proposal and contributions
    A->>M: Retrieve budget and calculate funding
    M->>D: Retrieve authenticated business data
    D-->>M: Budget and contributions
    M-->>A: Funding calculation
    A->>A: Policy Gate and Self-Correction
    A->>P: Save interrupted workflow
    A->>D: Publish result as PENDING
    Note over A: First Python process ends
    H->>D: Authenticate and approve or reject
    D-->>H: Decision recorded
    Note over A: New Python process starts
    A->>P: Restore checkpoint using thread ID
    P-->>A: Restore previous workflow state
    A->>D: Retrieve authenticated decision
    D-->>A: APPROVED or REJECTED
    A->>A: Resume and finalize workflow
    A->>P: Save final checkpoint
```

The integration was manually validated using two independent Python executions.

---

## 17. Project Structure

    agent/
    ├── README.md
    ├── baladiya_agent.py
    ├── baladiya_persistence.py
    ├── baladiya_persistent_demo.py
    ├── baladiya_ml_demo.py
    ├── baladiya_voting_agent.py
    ├── django_api_client.py
    ├── baladiya_django_demo.py
    ├── baladiya_django_persistent_demo.py
    ├── skill_context_loader.py
    └── skills/
        ├── darja_proposal_clusterer.py
        ├── quadratic_funding.py
        ├── proposal_deduplication.py
        ├── project_cost_estimator.py
        ├── voice_transcription.py
        ├── tunisovereign_skills.py
        ├── darja-proposal-clusterer/
        │   └── SKILL.md
        ├── quadratic-funding/
        │   └── SKILL.md
        └── zk-soulbound-residency-voter/
            └── SKILL.md

    mcp_server/
    └── baladiya_mcp.py

    backend/
    └── tunisovereign_core/
        └── baladiya_ml.py

    contracts/
    ├── TuniSovereignLedger.sol
    └── web3_zk_client.py

    tests/
    ├── test_django_integration.py
    ├── test_django_persistent_workflow.py
    └── Other agent and integration tests

This structure highlights the files relevant to the Student 3 module. It is not an exhaustive repository listing.

---

## 18. Installation

Execute commands from the project root.

Clone the repository:

    git clone https://github.com/melekferjani05-mf/baladiya-trust.git

    cd baladiya-trust

    git switch feature/ai-agent-mcp

Create a virtual environment:

    python -m venv .venv

Activate it on Windows PowerShell:

    .\.venv\Scripts\Activate.ps1

Install the required dependencies:

    python -m pip install -r requirements.txt

Check the environment:

    python -m pip check

The demonstrated development environment uses Windows and Python 3.14.

Configure the Groq API key securely:

    $env:GROQ_API_KEY = python -c "import getpass; print(getpass.getpass('Groq API Key: ').strip())"

Never commit API keys, JWT tokens, database passwords or private credentials.

---

## 19. Running the Demonstrations

### 19.1 Independent Agent

    $env:BALADIYA_DATA_MODE = "SIMULATED"

    python -m agent.baladiya_agent

The demonstration processes a road repair proposal and requests manual approval.

### 19.2 Machine Learning Demonstration

    python -m agent.baladiya_ml_demo

The demonstration processes simulated construction telemetry.

The critical anomaly scenario is expected to stop with:

    REQUIRES_REVIEW

### 19.3 PostgreSQL Initialization

Create the dedicated PostgreSQL database and role before initialization.

    python -m agent.baladiya_persistence

Start a simulated persistent workflow:

    python -m agent.baladiya_persistent_demo start demo-001

Resume the same workflow:

    python -m agent.baladiya_persistent_demo resume demo-001

### 19.4 Django REST Configuration

The Django backend is maintained on the feature/backend-auth branch.

It must be started in a separate checkout or integrated environment.

Apply the backend migrations:

    python manage.py migrate

Start the development server:

    python manage.py runserver 127.0.0.1:8000

Create an AGENT_SERVICE account and an auditor account in the local demonstration database.

Configure the agent terminal:

    $env:DJANGO_API_URL = "http://127.0.0.1:8000"

    $env:DJANGO_AGENT_USERNAME = "baladiya_agent"

    $env:DJANGO_AGENT_PASSWORD = python -c "import getpass; print(getpass.getpass('Agent password: '))"

    $env:BALADIYA_DATA_MODE = "DJANGO"

    $env:BALADIYA_FISCAL_YEAR = "2026"

Verify authentication:

    python -c "from agent.django_api_client import DjangoAPIClient; print(DjangoAPIClient().login())"

### 19.5 Django Workflow

A municipality, annual budget, citizen proposal and contributions must already exist in Django.

Select an existing demonstration proposal:

    $env:DEMO_PROPOSAL_ID = "1"

Start the workflow:

    python -m agent.baladiya_django_demo

The program waits for an authenticated Django decision.

### 19.6 Persistent Django Workflow

Start a new workflow using an existing demonstration proposal:

    python -m agent.baladiya_django_persistent_demo start django-pg-001 --proposal-id 2

The program saves its checkpoint and publishes its result to Django.

An authenticated auditor must record a decision using:

    POST /api/v1/agent-results/{result_id}/decide/

Example request body:

    {"human_decision": "APPROVED"}

Resume the workflow:

    python -m agent.baladiya_django_persistent_demo resume django-pg-001

Use the actual proposal and result identifiers returned by the backend.

Use a new thread ID for every independent workflow demonstration.

---

## 20. Automated Testing

The AI module contains tests covering:

- Darja classification.
- Semantic analysis and fallback behavior.
- Quadratic Funding.
- Proposal deduplication.
- Cost estimation.
- Voice transcription.
- MCP communication.
- Context discovery and activation.
- LangGraph workflow execution.
- Policy validation.
- Self-correction.
- Human approval and rejection.
- PostgreSQL checkpoint persistence.
- Machine Learning integration.
- Simulated residency voting.
- Django REST client integration.
- Persistent Django workflow result consistency.

### Run the Complete Test Suite

Use simulation mode for independent regression tests.

    $env:BALADIYA_DATA_MODE = "SIMULATED"

To include the PostgreSQL integration test, the local PostgreSQL database must be available.

    $env:BALADIYA_TEST_POSTGRES = "1"

Run the validated local test configuration:

    python -c "import pytest; import contracts.web3_zk_client as zk; zk.WEB3_AVAILABLE = False; raise SystemExit(pytest.main(['tests/', '-q', '-s']))"

Blockchain tests use the local simulation configuration.

### Latest Validation Results

| Test Suite | Result |
|---|---:|
| Existing AI and integration tests | 97 passed |
| Django REST and FastMCP tests | 11 passed |
| Persistent Django workflow tests | 7 passed |
| Total Student 3 test suite | 115 passed |
| Independent Django backend suite | 22 passed |

Total across the two separate test suites:

    137 passed

The Django-specific automated tests include mocked API responses.

Real Django REST communication, authenticated approval and PostgreSQL checkpoint restoration were additionally validated through manual end-to-end demonstrations.

---

## 21. End-to-End Validation

### Demonstration 1 — Django and LangGraph

Validated operations:

- JWT authentication.
- Proposal retrieval.
- Municipal budget retrieval.
- Citizen contribution aggregation.
- MCP funding calculation.
- Automatic financial correction.
- Publication of the workflow result.
- Authenticated auditor approval.
- LangGraph workflow resumption.

Final result:

    HUMAN_APPROVED
    Django LangGraph integration: SUCCESS

### Demonstration 2 — Django and PostgreSQL

Validated thread:

    django-pg-001

Semantic analysis:

    GROQ_LLM

Fallback used:

    False

Financial data source:

    DJANGO_REST_API

Correction attempts:

    1

Authenticated human decision:

    APPROVED

Final result:

    Status: HUMAN_APPROVED
    approved: True
    funds_released: False
    simulation_only: True

    Django PostgreSQL LangGraph integration: SUCCESS

The workflow was restored in a new Python process after the original process had terminated.

---

## 22. Dashboard Integration Contract

The main financial agent entry point is:

    from agent.baladiya_agent import build_baladiya_agent

The dedicated voting agent entry point is:

    from agent.baladiya_voting_agent import build_baladiya_voting_agent

The Django integration client is:

    from agent.django_api_client import DjangoAPIClient

Structured workflow outputs include:

- thread_id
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

The dashboard can retrieve published financial results using:

    GET /api/v1/agent-results/

Filter by thread:

    GET /api/v1/agent-results/?thread_id=django-pg-001

Filter by decision:

    GET /api/v1/agent-results/?human_decision=PENDING

Filter by proposal:

    GET /api/v1/agent-results/?proposal=2

The dashboard must use the same thread identifier when resuming a persistent workflow.

Financial approval must be performed through an authenticated Django reviewer account.

Passwords and service credentials must never be exposed in the frontend.

GraphQL, SSE and dashboard orchestration remain collective integration responsibilities.

---

## 23. Current Limitations

The following limitations must be considered when evaluating the current implementation:

- Municipal business data used in demonstrations is fictional.
- Public works unit prices are simulated.
- Financial approval does not release real public funds.
- The current LangGraph correction workflow handles one project at a time.
- The ML integration uses direct Python execution rather than live gRPC telemetry.
- Missing telemetry is explicitly marked NOT_CHECKED.
- Persistent ML inspection history is not implemented.
- The MCP server starts a separate process for each tool call.
- ZK residency verification is demonstrated using local simulation.
- Real cryptographic ZK verification and on-chain settlement remain collective integration tasks.
- Automatic JWT refresh is not implemented.
- Regional object-level authorization requires further review.
- Concurrent funding reservations and atomic budget allocation are not implemented.
- Backend deployment requires a sufficiently strong secret key.
- Django and PostgreSQL workflow checkpoints are stored independently.
- Production deployment and complete Docker orchestration require further collective validation.

---

## 24. Conclusion

The Student 3 module implements a stateful agentic architecture combining LangGraph, FastMCP, specialized Agent Skills, semantic artificial intelligence, deterministic financial calculations and human supervision.

The integration with Django REST APIs enables authenticated access to municipal business data and persistent recording of human decisions.

PostgreSQL checkpointing enables interrupted workflows to resume across independent Python processes.

The implementation has been validated through 115 automated tests and successful manual integration demonstrations.

The module provides the AI orchestration foundation for the collective Baladiya-Trust platform.

---

## Author

Melek Ferjani — Student 3

3BI2 — Higher Institute of Management of Tunis

TuniSovereign-AI — Baladiya-Trust

Academic Year 2026–2027

<!-- Baladiya-Trust - Technical responsibilities: Melek Ferjani -->
