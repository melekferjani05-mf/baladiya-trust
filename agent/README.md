
# Baladiya-Trust — AI Agent & MCP Architecture

## 1. Project Overview

- Project: TuniSovereign-AI
- Track 4: Baladiya-Trust
- Module: SOA — DS2
- Responsibility: Student 3 — AI Agent, MCP and Agent Skills

Baladiya-Trust is a participatory municipal budgeting
system designed to process citizen proposals in
Tunisian Darja, estimate public works costs and
calculate fair municipal funding allocations.

## 2. Implemented Features

- Tunisian Darja, Arabizi, Arabic and French analysis.
- Semantic classification using Groq LLM.
- Deterministic keyword-based fallback.
- Voice transcription using Whisper.
- Semantic duplicate detection.
- Public works cost estimation.
- Single-project and multi-project Quadratic Funding.
- Custom FastMCP server.
- Stateful and cyclic LangGraph orchestration.
- Conditional workflow routing.
- Automatic financial self-correction.
- Human-in-the-Loop approval and rejection.
- Persistent PostgreSQL checkpointing.
- Progressive Context Loading using AGENTS.md
  and SKILL.md files.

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
    E -->|No| F[Municipal Budget]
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

The Policy Gate and Self-Correction nodes form a
bounded cyclic workflow with a maximum of two
automatic correction attempts.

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
residency verification and blockchain integration module.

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

### Prompt

- municipal_auditor_prompt

LangGraph communicates with FastMCP through a real
MCP client session using a separate server process.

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

Possible final decisions:

- HUMAN_APPROVED
- HUMAN_REJECTED
- REQUIRES_REVIEW

Human approval validates a simulation only.
No real public funds are released.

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
| PostgreSQL Persistence | 1 |
| Skill Context Loader | 5 |
| TOTAL | 82 |

The test suite includes unit tests, mocked LLM calls,
real MCP communication and PostgreSQL integration.

Without the optional PostgreSQL test, the expected
result is 81 passed and 1 skipped.

## 14. Security and Transparency

- API keys and passwords are not hardcoded.
- Personal audio recordings must not be committed.
- Citizen input is treated as data, not instructions.
- Uncertain duplicates require human review.
- Financial self-correction is deterministic.
- Original funding calculations are preserved.
- Real fund transfers are disabled.

## 15. Current Limitations and Integration

Municipal budgets, unit costs and demonstration
contributions are simulated.

The current LangGraph financial correction handles
one project at a time.

The following collective integrations remain required:

- Django REST API and database integration.
- Authenticated municipal reviewer roles.
- ML anomaly verification.
- gRPC telemetry integration.
- ZK residency verification.
- Blockchain commitments.
- Dashboard and n8n integration.
- Complete Docker deployment.

These modules must be connected and tested before
claiming full end-to-end system validation.
