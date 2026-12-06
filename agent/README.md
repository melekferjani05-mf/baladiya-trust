# Baladiya-Trust — AI Agent & MCP Architecture

## 1. Project Overview

- Project: TuniSovereign-AI
- Track 4: Baladiya-Trust
- Module: SOA - DS2
- Responsibility: AI Agent, MCP and Agent Skills

Baladiya-Trust is a participatory municipal budgeting
system designed to process citizen proposals in
Tunisian Darja, estimate public works costs,
calculate fair municipal funding allocations,
detect construction project anomalies and simulate
citizen residency voting.

## 2. Implemented Features

- Tunisian Darja, Arabizi, Arabic and French analysis.
- Semantic classification using Groq LLM.
- Deterministic keyword-based fallback.
- Voice transcription using Whisper.
- Semantic duplicate detection.
- Public works cost estimation.
- Single-project and multi-project Quadratic Funding.
- Custom FastMCP server with seven tools.
- Stateful and cyclic LangGraph orchestration.
- Conditional workflow routing.
- Automatic financial self-correction.
- Human-in-the-Loop approval and rejection.
- Persistent PostgreSQL checkpointing.
- Progressive Context Loading using AGENTS.md
  and three SKILL.md files.
- Machine Learning integration with Student 2.
- Construction project anomaly detection.
- Conditional funding interruption when anomalies
  or ML service errors are detected.
- Soulbound residency voter skill integration
  with Student 4.
- Dedicated LangGraph voting workflow.
- Simulated citizen eligibility verification.
- SHA-256 voter nullifier generation.
- 97 successfully executed automated tests.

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
| Web3.py | Blockchain communication |
| Solidity | Smart contract implementation |
| py-solc-x | Solidity compilation |
| Foundry Anvil | Local blockchain integration target |
| SHA-256 | Cryptographic commitments and nullifiers |
| Pytest | Automated testing |
| Git / GitHub | Version control |

## 4. Agent Architecture

### 4.1 Municipal Funding Workflow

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

The funding workflow is implemented using LangGraph
StateGraph and contains ten processing nodes.

The Policy Gate and Self-Correction nodes form a
bounded cyclic workflow with a maximum of two
automatic correction attempts.

The Anomaly Detection node integrates the Machine
Learning module developed by Student 2.

### 4.2 Citizen Residency Voting Workflow

```mermaid
flowchart TD
    A([START]) --> B[Voting Intake]
    B --> C[Residency Voting]
    C --> D[Activate Residency Skill]
    D --> E[FastMCP Voting Tool]
    E --> F[Residency Voter Skill]
    F --> G{Eligibility Result}
    G -->|Eligible| H[SIMULATED_VOTE_ACCEPTED]
    G -->|Not eligible| I[RESIDENCY_REJECTED]
    G -->|Service error| J[REQUIRES_REVIEW]
    H --> K([END])
    I --> K
    J --> K
```

The voting workflow contains two registered
LangGraph processing nodes:

- voting_intake
- residency_voting

The remaining diagram elements represent internal
operations and execution outcomes.

The voting workflow is independent from the
municipal funding workflow.

This separation prevents unintended vote registration
during proposal analysis or financial calculations.

## 5. Agent Skills

### 5.1 DarjaProposalClustererSkill

Classifies citizen proposals into:

- ROADS
- LIGHTING
- WASTE
- EDUCATION
- OTHER

Uses Groq for semantic understanding and a
keyword-based fallback when semantic analysis fails.

Implementation:

    agent/skills/darja_proposal_clusterer.py

Instructions:

    agent/skills/darja-proposal-clusterer/SKILL.md

### 5.2 QuadraticFundingMathSkill

Calculates municipal matching allocations based
on citizen contributions.

Formula:

    QF = (sum(sqrt(contribution_i))) ** 2

    Matching = max(0, QF - total_contributions)

Supports budget-constrained allocation across
multiple projects.

Implementation:

    agent/skills/quadratic_funding.py

Instructions:

    agent/skills/quadratic-funding/SKILL.md

### 5.3 ZKSoulboundResidencyVoterSkill

Developed by Student 4 and integrated into the
dedicated LangGraph voting workflow through FastMCP.

Supports simulated citizen eligibility verification
and deterministic voter nullifier generation.

Implementation:

    agent/skills/tunisovereign_skills.py

Instructions:

    agent/skills/zk-soulbound-residency-voter/SKILL.md

Blockchain client:

    contracts/web3_zk_client.py

The integrated voting tool operates exclusively
in simulation mode.

It does not verify a complete cryptographic
zero-knowledge proof or execute real votes.

### Supporting Components

- ProposalDeduplicator
- ProjectCostEstimator
- VoiceTranscriber
- SkillContextLoader
- BaladiyaWeb3ZKClient

## 6. Custom FastMCP Server

Server name: BaladiyaTreasuryMCP

Transport: stdio

Implementation:

    mcp_server/baladiya_mcp.py

### Resources

- baladiya://municipality/{municipality}/budget-policy
- baladiya://public-works/unit-costs

### Tools

| Tool | Purpose |
|---|---|
| get_municipal_budget | Retrieve municipal budget policy |
| analyze_citizen_proposal | Analyze and classify Darja proposals |
| calculate_quadratic_funding | Calculate municipal matching |
| estimate_project_cost | Estimate public works costs |
| compare_citizen_proposals | Detect potential duplicate proposals |
| detect_project_anomaly | Execute the ML anomaly detection module |
| simulate_residency_vote | Simulate citizen residency voting |

### Prompt

- municipal_auditor_prompt

LangGraph communicates with FastMCP through a real
MCP client session using a separate server process.

The detect_project_anomaly tool connects the
agent to the Machine Learning module developed
by Student 2.

The simulate_residency_vote tool connects the
voting workflow to the residency skill developed
by Student 4.

## 7. Progressive Context Loading

Three levels of context are implemented:

1. Global instructions from AGENTS.md.
2. Skill discovery using names and descriptions.
3. On-demand activation of detailed SKILL.md files.

The three registered skills are:

- darja-proposal-clusterer
- quadratic-funding
- zk-soulbound-residency-voter

The Darja skill injects global instructions and
its specialized context into the Groq system prompt.

Quadratic Funding remains deterministic and does
not depend on LLM-generated financial calculations.

The residency voter skill is activated independently
during explicit voting operations.

The context_trace field records activated contexts.

Implementation:

    agent/skill_context_loader.py

Run the context loading demonstration:

    python -m agent.skill_context_loader

## 8. Human-in-the-Loop

The funding agent uses LangGraph interrupt() to suspend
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

Run the municipal funding demonstration:

    python -m agent.baladiya_agent

The demonstration processes a road repair proposal,
calculates funding, corrects excessive municipal
matching and requests human approval.

Enter yes or no when prompted.

When no construction telemetry is provided,
the anomaly detection step is marked NOT_CHECKED
and the funding workflow continues.

Run the Machine Learning demonstration:

    python -m agent.baladiya_ml_demo

The demonstration detects a critical construction
anomaly and interrupts the funding workflow
before financial calculations.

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

The corrected allocation is then submitted
for human approval.

## 13. Automated Testing

### Standard Test Suite

Run the complete suite with blockchain tests
forced into local simulation mode:

```powershell
Remove-Item Env:BALADIYA_TEST_POSTGRES -ErrorAction SilentlyContinue
python -c "import pytest; import contracts.web3_zk_client as zk; zk.WEB3_AVAILABLE = False; raise SystemExit(pytest.main(['tests/', '-q']))"
```

Expected result:

    96 passed, 1 skipped

### PostgreSQL Integration Testing

Enable the optional PostgreSQL integration test:

```powershell
$env:BALADIYA_TEST_POSTGRES = "1"
```

Run the complete test suite with interactive
terminal input enabled:

```powershell
python -c "import pytest; import contracts.web3_zk_client as zk; zk.WEB3_AVAILABLE = False; raise SystemExit(pytest.main(['tests/', '-q', '-s']))"
```

Enter the PostgreSQL password when prompted.

Validated result:

    97 passed

Disable the optional PostgreSQL test after execution:

```powershell
Remove-Item Env:BALADIYA_TEST_POSTGRES -ErrorAction SilentlyContinue
```

### Validated Results

| Component | Passed Tests |
|---|---:|
| Darja Proposal Clusterer | 15 |
| Quadratic Funding | 13 |
| Proposal Deduplication | 10 |
| Project Cost Estimation | 10 |
| Voice Transcription | 8 |
| FastMCP | 8 |
| LangGraph Funding Workflow | 12 |
| ML Conditional Workflow | 5 |
| PostgreSQL Persistence | 1 |
| Skill Context Loader | 5 |
| Blockchain and ZK Local Mode | 5 |
| LangGraph Voting Workflow | 5 |
| TOTAL | 97 |

The test suite includes:

- Unit testing.
- Mocked LLM responses.
- Real MCP protocol communication.
- Financial calculation validation.
- Conditional LangGraph routing.
- Human approval and rejection.
- PostgreSQL checkpoint persistence.
- Progressive Context Loading.
- Machine Learning workflow testing.
- Local blockchain logic testing.
- Simulated residency voting.

Blockchain tests were validated in local mode.
Real on-chain execution is not covered by this result.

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
- Missing residency verification results in rejection.
- Voting operations are independent from funding.
- The voting tool only accepts fictional DEMO- identifiers.
- Simulated transactions are explicitly identified.
- No real blockchain transaction is triggered
  by the integrated voting workflow.
- Persistent duplicate vote prevention is not
  guaranteed by the current simulation.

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

```mermaid
flowchart TD
    A[LangGraph Agent] --> B[FastMCP Client]
    B --> C[detect_project_anomaly]
    C --> D[Student 2 ML Module]
    D --> E[Anomaly Report]
    E --> F{Anomaly detected?}
    F -->|Yes or service error| G[REQUIRES_REVIEW]
    F -->|No| H[Continue Funding]
```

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
results for dashboard integration.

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

## 16. Blockchain and Residency Voting Integration — Student 4

The voting workflow integrates the residency voter
skill and blockchain client developed by Student 4.

### Source Components

    agent/skills/tunisovereign_skills.py
    contracts/web3_zk_client.py
    contracts/TuniSovereignLedger.sol
    agent/skills/zk-soulbound-residency-voter/SKILL.md
    agent/baladiya_voting_agent.py
    tests/test_blockchain_zk.py
    tests/test_baladiya_voting_agent.py

### Integrated Components

- ZKSoulboundResidencyVoterSkill.
- BaladiyaWeb3ZKClient.
- TuniSovereignLedger Solidity contract source.
- SHA-256 voter nullifiers.
- Dedicated LangGraph voting workflow.
- Progressive Context Loading.
- FastMCP tool: simulate_residency_vote.

### Integration Architecture

```mermaid
flowchart TD
    A[Explicit Voting Request] --> B[LangGraph Voting Agent]
    B --> C[Progressive Context Loading]
    C --> D[FastMCP]
    D --> E[simulate_residency_vote]
    E --> F[ZKSoulboundResidencyVoterSkill]
    F --> G[BaladiyaWeb3ZKClient]
    G --> H[Local Simulation]
    H --> I[Eligibility and Nullifier Result]
```

### Input Parameters

| Parameter | Type | Description |
|---|---|---|
| citizen_id | str | Fictional citizen identifier beginning with DEMO- |
| municipality | str | Municipality name |
| proposal_id | str | Municipal proposal identifier |
| residency_verified | bool | Explicit simulated residency verification |

### Output Parameters

| Parameter | Description |
|---|---|
| eligible | Simulated eligibility result |
| municipality | Municipality name |
| proposal_id | Proposal identifier |
| voter_nullifier | Deterministic SHA-256 voter nullifier |
| tx_hash | Simulated transaction hash |
| mode | Execution mode |
| simulation_only | Indicates simulation |
| persistent_duplicate_check | Indicates persistent duplicate checking |
| context_trace | Activated context files |
| status | Execution status |

### Conditional Routing

| Scenario | Status |
|---|---|
| Verified simulated residency | SIMULATED_VOTE_ACCEPTED |
| Unverified residency | RESIDENCY_REJECTED |
| Missing residency verification | RESIDENCY_REJECTED |
| MCP service failure | REQUIRES_REVIEW |
| Invalid MCP response | REQUIRES_REVIEW |

### Python Entry Point

```python
from agent.baladiya_voting_agent import (
    build_baladiya_voting_agent
)
```

### Demonstration

```powershell
python -c "import asyncio; from pprint import pprint; from agent.baladiya_voting_agent import build_baladiya_voting_agent; pprint(asyncio.run(build_baladiya_voting_agent().ainvoke({'citizen_id': 'DEMO-001', 'municipality': 'Kasserine', 'proposal_id': 'P001', 'residency_verified': True})))"
```

Expected result:

    eligible: True
    status: SIMULATED_VOTE_ACCEPTED
    simulation_only: True
    persistent_duplicate_check: False

The generated transaction hash represents
a simulated transaction only.

### Validation

- Five blockchain tests passed in local mode.
- Five LangGraph voting tests passed.
- Direct FastMCP tool execution validated.
- Real MCP protocol communication validated.
- Third SKILL.md successfully discovered.
- Independent Skill activation validated.
- Dedicated voting workflow demonstrated successfully.

### Current Limitations

The integrated voting workflow runs exclusively
in simulation mode.

No real blockchain transaction is executed.

SHA-256 commitments and deterministic nullifiers
do not constitute a complete cryptographic
zero-knowledge proof protocol.

A genuine Soulbound Token verification mechanism
has not been demonstrated by this integration.

The local voter registry is stored in memory
and is not persistent across MCP calls.

Persistent duplicate vote prevention requires
a shared registry or a secured deployed contract.

Residency verification must originate from a
trusted and authenticated source.

Blockchain settlement must not be automatically
triggered during proposal analysis or voting.

The settlement implementation requires stable
settlement identifiers, replay protection and
access controls before real disbursement.

## 17. Dashboard Integration — Student 5

### Funding Agent

The main Python entry point is:

```python
from agent.baladiya_agent import build_baladiya_agent
```

The funding agent exposes structured results:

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

These fields can be used by the dashboard to display:

- Citizen proposal categories.
- Municipal budgets.
- Estimated public works costs.
- Citizen contributions.
- Municipal matching.
- Financial compliance.
- Machine Learning anomalies.
- Agent execution traces.
- Human approval decisions.

The dashboard must support the LangGraph
interrupt/resume mechanism using the same thread ID
and the same checkpoint state.

### Voting Agent

The voting workflow entry point is:

```python
from agent.baladiya_voting_agent import (
    build_baladiya_voting_agent
)
```

The voting agent exposes:

- voting_result
- context_trace
- skills_trace
- status
- final_explanation

The dashboard may display:

- Simulated citizen eligibility.
- Municipality.
- Proposal identifier.
- Voter nullifier.
- Simulated transaction hash.
- Voting status.
- Execution trace.

Simulated blockchain results must be explicitly
identified as demonstrations in the user interface.

### Remaining Dashboard Integration

- GraphQL endpoints.
- Streamlit interface.
- WebSockets or SSE events.
- n8n workflow integration.
- Authenticated reviewer interface.

## 18. Project Structure

    agent/
        baladiya_agent.py
        baladiya_voting_agent.py
        baladiya_ml_demo.py
        baladiya_persistence.py
        baladiya_persistent_demo.py
        skill_context_loader.py
        README.md
        skills/
            darja_proposal_clusterer.py
            quadratic_funding.py
            proposal_deduplication.py
            project_cost_estimator.py
            voice_transcription.py
            tunisovereign_skills.py
            darja-proposal-clusterer/
                SKILL.md
            quadratic-funding/
                SKILL.md
            zk-soulbound-residency-voter/
                SKILL.md

    mcp_server/
        baladiya_mcp.py

    contracts/
        TuniSovereignLedger.sol
        web3_zk_client.py

    backend/
        tunisovereign_core/
            baladiya_ml.py

    simulator/
        baladiya_simulator.py

    tests/
        test_baladiya_agent.py
        test_baladiya_voting_agent.py
        test_baladiya_mcp.py
        test_blockchain_zk.py
        test_darja_proposal_clusterer.py
        test_quadratic_funding.py
        test_proposal_deduplication.py
        test_project_cost_estimator.py
        test_voice_transcription.py
        test_skill_context_loader.py

    AGENTS.md
    requirements.txt

This structure presents the components used by
the integrated Baladiya agent workflows.

## 19. Current Limitations and Collective Integration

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

The three Agent Skills are implemented and
integrated into the funding and voting workflows.

However, real residency verification, persistent
vote registration and genuine cryptographic
zero-knowledge proof verification remain necessary
for production use.

The following collective integrations remain required:

- Django REST API and database integration.
- Authenticated municipal reviewer roles.
- Real municipal budgets and citizen contributions.
- Real gRPC telemetry retrieval.
- Persistent ML inspection history.
- Trusted residency verification.
- Persistent duplicate vote prevention.
- Genuine cryptographic ZK proof verification.
- Secure on-chain voting.
- Blockchain settlement and transaction auditing.
- Dashboard and GraphQL integration.
- WebSockets or SSE event integration.
- n8n automation.
- Complete Docker deployment.

These modules must be connected and tested before
claiming full end-to-end system validation.

## 20. Implementation Summary

| Component | Result |
|---|---|
| Agent Skills | 3 |
| SKILL.md files | 3 |
| Global AGENTS.md | Implemented |
| FastMCP Tools | 7 |
| FastMCP Resources | 2 |
| FastMCP Prompts | 1 |
| LangGraph Workflows | 2 |
| Funding Workflow Nodes | 10 |
| Voting Workflow Nodes | 2 |
| PostgreSQL Checkpointing | Validated |
| Human-in-the-Loop | Validated |
| Financial Self-Correction | Validated |
| ML Integration | Validated in simulation |
| Residency Voting Integration | Validated in simulation |
| Automated Tests | 97 passed |

The AI Agent and MCP architecture provides a
functional and tested foundation for the collective
Baladiya-Trust system.

The current implementation demonstrates modular
service orchestration, deterministic financial
calculations, semantic citizen proposal analysis,
progressive skill activation, anomaly detection
and simulated residency voting.

Production-level blockchain security and full
collective application integration remain outside
the scope of the current validated simulation.