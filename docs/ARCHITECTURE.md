# Baladiya-Trust - Multi-Protocol Agentic Architecture

## DS2 2026-2027 - Track 4

## 1. Global Architecture

```mermaid
flowchart LR

    Citizen["Citizen - Darja Text / Voice"]
    Auditor["Municipal Auditor"]
    Simulator["Synthetic Telemetry Simulator"]

    subgraph L1["Layer 1 - Multi-Protocol APIs"]
        REST["Django REST - JWT / RBAC"]
        GRPC["gRPC - Protocol Buffers"]
        GQL["Strawberry GraphQL - Pending"]
        SSE["SSE - Pending"]
    end

    subgraph L2["Layer 2 - Stateful AI Agent"]
        LG["LangGraph StateGraph"]
        LLM["Groq LLM / Whisper"]
        POLICY["Policy Gate"]
        CORRECT["Self-Correction"]
        HUMAN["Human Approval Interrupt"]

        LG --> LLM
        LG --> POLICY
        POLICY -->|Correctable| CORRECT
        CORRECT --> POLICY
        POLICY -->|Compliant| HUMAN
    end

    subgraph L3["Layer 3 - MCP and Agent Skills"]
        MCP["BaladiyaTreasuryMCP"]
        DARJA["Darja Proposal Clusterer"]
        QF["Quadratic Funding Skill"]
        ZKSKILL["ZK Residency Voter Skill"]

        MCP --> DARJA
        MCP --> QF
        MCP --> ZKSKILL
    end

    subgraph L4["Layer 4 - ML and Forecasting"]
        ML["Isolation Forest"]
        ZSCORE["Rolling Z-Score"]
        FORECAST["Progress Forecasting"]
    end

    subgraph L5["Layer 5 - Blockchain and ZK"]
        WEB3["Web3 Client - Simulation"]
        SOL["Solidity Smart Contract"]
        CHAIN["On-chain Settlement - Pending"]

        WEB3 -.-> SOL
        SOL -.-> CHAIN
    end

    subgraph L6["Layer 6 - Programmatic Dashboard"]
        UI["Streamlit - Pending Integration"]
        MAP["Governorate Map"]
        CHART["Telemetry Charts"]
        TRACE["Agent Trace Viewer"]
        VERIFY["Blockchain Verifier"]

        UI -.-> MAP
        UI -.-> CHART
        UI -.-> TRACE
        UI -.-> VERIFY
    end

    subgraph DATA["Shared Data Infrastructure"]
        ORM["Django ORM"]
        DB[("SQLite / PostgreSQL Domain DB")]
        PG[("PostgreSQL Checkpoints")]
        ORM --> DB
    end

    N8N["n8n Boundary Automation - Pending"]

    Citizen --> REST
    Citizen --> LG
    Auditor --> REST

    Simulator -->|StreamTelemetry| GRPC
    GRPC --> ML
    ML --> FORECAST
    GRPC -->|Persistent mode| ORM

    REST --> ORM
    LG -->|Authenticated REST| REST
    LG -->|MCP stdio| MCP
    LG --> PG

    MCP -->|Budget and contributions| REST
    MCP -->|EvaluateChantier| GRPC
    MCP -->|Direct ML mode| ML

    ZKSKILL --> WEB3

    GQL -.-> ORM
    UI -.-> GQL
    UI -.-> REST
    SSE -.-> UI
    ORM -.-> SSE
    REST -.-> N8N

    classDef validated fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef simulation fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef pending fill:#f1f5f9,stroke:#64748b,color:#334155,stroke-dasharray:5 5

    class REST,GRPC,LG,LLM,POLICY,CORRECT,HUMAN,MCP,DARJA,QF,ML,ZSCORE,FORECAST,ORM,PG validated
    class Simulator,ZKSKILL,WEB3,SOL simulation
    class GQL,SSE,UI,MAP,CHART,TRACE,VERIFY,CHAIN,N8N pending
```

## 2. Architecture Legend

- Green: implemented and validated components.
- Orange: synthetic data or simulation-based components.
- Grey dashed: pending collective integration.
- Solid arrows: implemented communication paths.
- Dashed arrows: target or unvalidated integration paths.

## 3. Six Architectural Layers

| Layer | Main technologies | Implementation status |
|---|---|---|
| 1. Multi-Protocol APIs | Django REST, JWT, gRPC, GraphQL, SSE | REST and gRPC validated; GraphQL and SSE pending |
| 2. Stateful AI Agent | LangGraph, Groq, Whisper, PostgreSQL | Validated |
| 3. MCP and Agent Skills | FastMCP, Python modular skills | Validated; ZK skill simulated |
| 4. ML and Forecasting | Isolation Forest, Rolling Z-Score | Validated on synthetic data |
| 5. Blockchain and ZK | Solidity, Web3.py, residency commitments | Local simulation validated |
| 6. Programmatic Dashboard | Streamlit, Plotly, maps and trace viewer | Pending collective integration |

## 4. Communication Protocols

| Communication | Protocol |
|---|---|
| Citizen and auditor to Django | REST / JSON / HTTP |
| Simulator to telemetry server | gRPC client streaming / Protobuf |
| Agent to MCP server | MCP / JSON-RPC over stdio |
| MCP to telemetry server | gRPC unary RPC |
| Agent and MCP to Django | Authenticated REST / JWT |
| Dashboard to Django | GraphQL / REST - target |
| Live updates | SSE - target |
| Web3 client to blockchain | Ethereum JSON-RPC - target |

## 5. Architectural Design Decisions

- REST is used for authenticated domain operations.
- gRPC is used for construction telemetry ingestion and anomaly evaluation.
- GraphQL is intended for flexible dashboard data retrieval.
- FastMCP exposes reusable domain tools to the agent.
- LangGraph manages state, conditional routing and bounded correction loops.
- PostgreSQL checkpoints support interrupted agent workflow recovery.
- Human approval is required before financial decisions.
- n8n is reserved for system boundary automation, not internal agent reasoning or high-frequency telemetry.

## 6. Validation Status

The integrated branch contains four student modules.

Recorded validation:
- 131 successful Pytest tests.
- 26 successful Django tests.
- Real LangGraph to FastMCP to gRPC to ML communication.
- Persistent telemetry restart recovery using SQLite.
- Persistent agent checkpoints using PostgreSQL.
- Authenticated auditor approval using Django REST.

The platform remains an academic prototype.

GraphQL, Streamlit, SSE, n8n and Docker orchestration
remain reserved for Student 5.

On-chain settlement, actual ZK proof verification
and PostgreSQL telemetry persistence are not yet validated.

No real municipal funds are transferred.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
