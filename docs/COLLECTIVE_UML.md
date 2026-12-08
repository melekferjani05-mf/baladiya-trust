# Baladiya-Trust - Collective UML Documentation

## DS2 2026-2027 - Track 4

This document describes the integrated implementation of Baladiya-Trust.

## 1. Domain Class Diagram

```mermaid
classDiagram

class StakeholderUser {
    +string username
    +string role
    +string governorate
    +string wallet_address
}

class Municipality {
    +string name
    +string governorate
    +datetime created_at
}

class MunicipalBudget {
    +int fiscal_year
    +decimal total_envelope
    +committed_amount
    +available_amount
}

class Proposal {
    +string title
    +text description
    +string category
    +string location
    +int quantity
    +decimal estimated_cost
    +string status
    +datetime created_at
}

class Vote {
    +datetime created_at
}

class Contribution {
    +decimal amount
    +datetime created_at
}

class PublicWorkProject {
    +decimal budget_allocated
    +string status
    +date started_at
}

class Milestone {
    +string title
    +int progress_pct
    +date due_date
    +bool completed
}

class AgentWorkflowResult {
    +string thread_id
    +JSON parsed_proposal
    +JSON funding_result
    +JSON anomaly_report
    +JSON policy_report
    +string human_decision
    +datetime decided_at
    +datetime created_at
}

class ChantierTelemetryReading {
    +string chantier_code
    +string governorate
    +JSON packet
    +JSON evaluation
    +bool is_anomaly
    +string anomaly_type
    +string severity
    +string data_source
    +datetime received_at
}

Municipality "1" -- "0..*" MunicipalBudget : owns
Municipality "1" -- "0..*" Proposal : receives

StakeholderUser "1" -- "0..*" Proposal : submits
StakeholderUser "1" -- "0..*" Vote : casts
StakeholderUser "1" -- "0..*" Contribution : contributes

Proposal "1" -- "0..*" Vote : receives
Proposal "1" -- "0..*" Contribution : receives

Proposal "1" -- "0..1" PublicWorkProject : becomes
MunicipalBudget "0..1" -- "0..*" PublicWorkProject : finances

PublicWorkProject "1" -- "0..*" Milestone : contains

Proposal "0..1" -- "0..*" AgentWorkflowResult : evaluated by
StakeholderUser "0..1" -- "0..*" AgentWorkflowResult : decides
```

ChantierTelemetryReading is currently an independent model.
Its chantier_code is not yet linked to PublicWorkProject
through a foreign key.

## 2. Sequence Diagram - Citizen Proposal and Funding

```mermaid
sequenceDiagram

actor Citizen
actor Auditor
participant API as Django REST API
participant DB as Django Database
participant Agent as LangGraph Agent
participant MCP as FastMCP
participant LLM as Groq LLM
participant PG as PostgreSQL Checkpoints

Citizen->>API: Authenticate and submit proposal
API->>DB: Save proposal
DB-->>API: Proposal identifier

Agent->>API: Authenticate agent service account
API-->>Agent: JWT access token

Agent->>API: Retrieve proposal and contributions
API->>DB: Read persisted data
DB-->>API: Proposal and contributions
API-->>Agent: Verified input

Agent->>MCP: Analyze Darja proposal
MCP->>LLM: Semantic interpretation
LLM-->>MCP: Structured analysis
MCP-->>Agent: Parsed proposal

Agent->>MCP: Compare existing proposals
MCP-->>Agent: Deduplication report

Agent->>MCP: Get municipal budget
MCP->>API: Retrieve available budget
API-->>MCP: Budget information
MCP-->>Agent: Municipal policy

Agent->>MCP: Estimate project cost
MCP-->>Agent: Cost estimate

Agent->>MCP: Calculate quadratic funding
MCP->>API: Verify contributions
API-->>MCP: Verified contributions
MCP-->>Agent: Funding recommendation

Agent->>Agent: Validate policy constraints

loop If correctable funding violation
    Agent->>Agent: Self-correct funding
    Agent->>Agent: Revalidate policy
end

Agent->>PG: Save interrupted workflow
Agent->>API: Publish pending workflow result
API->>DB: Persist recommendation

Auditor->>API: Submit authenticated decision
API->>DB: Save approval or rejection

Agent->>PG: Restore workflow checkpoint
Agent->>API: Retrieve auditor decision
API-->>Agent: Verified human decision
Agent->>Agent: Resume workflow

Note over Agent,DB: Approval does not release real funds
```

This sequence represents the validated persistent Django
funding demonstration with no construction telemetry supplied.
The Groq semantic path is shown; a keyword fallback is available.

## 3. Sequence Diagram - gRPC Anomaly Detection

```mermaid
sequenceDiagram

participant SIM as Telemetry Simulator
participant GRPC as gRPC Server
participant ML as Isolation Forest
participant DB as Django Database
participant Agent as LangGraph Agent
participant MCP as FastMCP
participant Client as gRPC Client

SIM->>GRPC: StreamTelemetry signed packets

GRPC->>GRPC: Verify HMAC signature

alt Valid signature
    GRPC->>ML: Evaluate telemetry
    ML-->>GRPC: Anomaly report and forecast
    GRPC->>DB: Persist telemetry and evaluation
    GRPC-->>SIM: IngestAck
else Invalid signature
    GRPC-->>SIM: Rejected packet count
end

Agent->>MCP: detect_project_anomaly
MCP->>Client: Evaluate chantier
Client->>GRPC: EvaluateChantier request
GRPC->>DB: Retrieve latest persisted evaluation
DB-->>GRPC: Stored ML report
GRPC-->>Client: EvaluationResponse
Client-->>MCP: Structured anomaly report
MCP-->>Agent: ML evaluation

alt Anomaly detected
    Agent->>Agent: Stop funding workflow
    Note over Agent: REQUIRES_REVIEW
else No anomaly detected
    Agent->>Agent: Continue budget verification
end
```

This sequence represents the integrated Django telemetry
storage mode. MEMORY mode remains available.

Restart recovery was validated using SQLite.

## 4. Agent Activity Diagram

```mermaid
flowchart TD

START([Start]) --> A[Intake text or voice]
A --> B[Darja proposal analysis]
B --> C[Semantic deduplication]

C --> D{Duplicate or uncertain?}
D -->|Yes| REVIEW[Requires human review]
D -->|No| E[Anomaly verification]

E --> F{Anomaly or verification error?}
F -->|Yes| REVIEW
F -->|No or telemetry absent| G[Retrieve municipal budget]

G --> H[Estimate project cost]
H --> I[Calculate quadratic funding]
I --> J[Policy Gate]

J --> K{Funding compliant?}
K -->|Yes| L[Human Approval Interrupt]
K -->|No| M{Correction possible?}

M -->|Yes and attempts remain| N[Self-Correction]
N --> J
M -->|No| REVIEW

L --> O{Human decision}
O -->|Approved| P[HUMAN_APPROVED]
O -->|Rejected| Q[Human rejection]

P --> END([End])
Q --> END
REVIEW --> END
```

The agent uses conditional routing and a bounded
self-correction loop.

The funding workflow does not execute blockchain transactions.

## 5. Model Responsibilities

| Model | Responsibility |
|---|---|
| StakeholderUser | Authentication and stakeholder roles |
| Municipality | Municipal administrative entity |
| MunicipalBudget | Annual financial envelope |
| Proposal | Citizen public works request |
| Vote | Individual citizen vote |
| Contribution | Citizen financial contribution |
| PublicWorkProject | Approved or planned construction project |
| Milestone | Construction progress milestone |
| AgentWorkflowResult | Agent recommendations and human decisions |
| ChantierTelemetryReading | Persistent telemetry and ML evaluations |

## 6. Business Constraints

- One municipal budget per municipality and fiscal year.
- One vote per citizen and proposal.
- One public works project per proposal.
- Unique agent workflow thread identifier.
- Funding recommendations must respect budget and cost constraints.
- Invalid telemetry signatures are rejected.
- Anomaly detection can stop the agent workflow.
- Financial approval requires human intervention.

## 7. Implementation Scope

Validated:

- Django REST and JWT authentication.
- Role-based access control.
- gRPC unary and client-streaming communication.
- Isolation Forest evaluation.
- LangGraph and FastMCP communication.
- Persistent PostgreSQL agent checkpoints.
- Django telemetry persistence and restart recovery using SQLite.

Simulation only:

- Municipal financial settlement.
- ZK-oriented residency voting.
- Construction telemetry and reference unit costs.

Pending collective integration:

- GraphQL.
- Final Streamlit dashboard.
- SSE.
- n8n.
- Docker orchestration.
- Real on-chain settlement validation.

The diagrams distinguish validated implementation from
the final target architecture.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
