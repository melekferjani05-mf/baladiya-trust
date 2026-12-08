# Baladiya-Trust — UML Documentation

**Student:** Melek Ferjani  
**Class:** 3BI2  
**Module:** Agentic AI, LangGraph, MCP & Agent Skills  
**Academic Year:** 2026–2027

## 1. UML Class Diagram

```mermaid
classDiagram
    direction TB

    class BaladiyaAgentState {
        <<TypedDict>>
        +str thread_id
        +str municipality
        +str darja_input
        +str audio_path
        +str project_id
        +str location
        +float quantity
        +list contributions
        +list existing_proposals
        +dict parsed_proposal
        +dict municipal_policy
        +dict cost_estimation
        +dict funding_result
        +dict original_funding_result
        +dict deduplication_report
        +dict anomaly_report
        +dict policy_report
        +dict human_decision
        +int correction_attempts
        +list skills_trace
        +list context_trace
        +str status
        +str final_explanation
    }

    class StateGraph {
        <<LangGraph>>
        +add_node()
        +add_edge()
        +add_conditional_edges()
        +compile()
    }

    class SkillContextLoader {
        +load_global_context()
        +discover_skills()
        +activate_skill(name)
        +get_loaded_skills()
    }

    class DarjaProposalClustererSkill {
        +execute(raw_text, municipality)
        +execute_semantic(raw_text, municipality, client)
    }

    class QuadraticFundingMathSkill {
        +execute(contributions, municipal_budget)
        +allocate_budget(projects, municipal_budget)
    }

    class ProposalDeduplicator {
        +compare(proposal_a, proposal_b, client)
    }

    class ProjectCostEstimator {
        +estimate(category, quantity)
    }

    class VoiceTranscriber {
        +transcribe(audio_path, client)
    }

    class ZKSoulboundResidencyVoterSkill {
        +execute(citizen_id, municipality, proposal_id, residency_verified)
    }

    class FastMCP {
        <<Framework>>
        +tool()
        +resource()
        +prompt()
        +run()
    }

    class DjangoAPIClient {
        +base_url
        +username
        +timeout
        +login()
        +get_municipalities()
        +get_municipality(name)
        +get_municipal_budget(municipality, fiscal_year)
        +get_proposal(proposal_id)
        +get_existing_proposals(municipality)
        +get_contributions(proposal_id)
        +get_projects(proposal_id)
        +save_workflow_result()
        +get_workflow_result(thread_id)
        +get_human_decision(thread_id)
    }

    class DjangoAPIError {
        <<Exception>>
    }

    class AsyncPostgresSaver {
        <<LangGraph>>
        +from_conn_string()
        +setup()
    }

    class BaladiyaVotingState {
        <<TypedDict>>
        +str citizen_id
        +str municipality
        +str proposal_id
        +bool residency_verified
        +dict voting_result
        +list context_trace
        +list skills_trace
        +str status
        +str final_explanation
    }

    StateGraph ..> BaladiyaAgentState : financial workflow
    StateGraph ..> BaladiyaVotingState : voting workflow
    StateGraph ..> SkillContextLoader : activates context
    StateGraph ..> VoiceTranscriber : transcribes audio
    StateGraph ..> FastMCP : uses MCP client
    StateGraph ..> AsyncPostgresSaver : persistent checkpoints

    FastMCP ..> DarjaProposalClustererSkill
    FastMCP ..> QuadraticFundingMathSkill
    FastMCP ..> ProposalDeduplicator
    FastMCP ..> ProjectCostEstimator
    FastMCP ..> ZKSoulboundResidencyVoterSkill
    FastMCP ..> DjangoAPIClient
    FastMCP ..> SkillContextLoader

    DarjaProposalClustererSkill ..> SkillContextLoader
    DjangoAPIClient ..> DjangoAPIError : raises
```

## 2. Main Class Responsibilities

| Class | Responsibility |
|---|---|
| BaladiyaAgentState | Stores the financial workflow state |
| StateGraph | Orchestrates workflow nodes and conditional transitions |
| SkillContextLoader | Discovers and activates specialized instructions |
| DarjaProposalClustererSkill | Classifies citizen proposals |
| QuadraticFundingMathSkill | Calculates deterministic funding allocations |
| ProposalDeduplicator | Detects potential duplicate proposals |
| ProjectCostEstimator | Estimates public works costs |
| VoiceTranscriber | Transcribes citizen audio |
| ZKSoulboundResidencyVoterSkill | Performs simulated residency verification |
| FastMCP | Exposes tools, resources and prompts |
| DjangoAPIClient | Provides authenticated REST communication |
| AsyncPostgresSaver | Stores persistent execution checkpoints |
| BaladiyaVotingState | Stores the dedicated voting workflow state |

## 3. UML Sequence Diagram

### Persistent Financial Workflow

```mermaid
sequenceDiagram
    actor Citizen
    participant D as Django REST API
    participant A as LangGraph Agent
    participant M as FastMCP
    participant G as Groq LLM
    participant P as PostgreSQL
    actor Auditor

    Citizen->>D: Submit municipal proposal
    A->>D: Authenticate as AGENT_SERVICE
    D-->>A: JWT access token
    A->>D: Retrieve proposal and contributions
    D-->>A: Business data

    A->>M: Analyze citizen proposal
    M->>G: Semantic analysis
    G-->>M: Category and intent
    M-->>A: Parsed proposal

    A->>M: Compare existing proposals
    M-->>A: Deduplication result

    opt Construction telemetry available
        A->>M: Detect project anomaly
        M-->>A: Anomaly report
    end

    A->>M: Retrieve municipal budget
    M->>D: Get available budget
    D-->>M: Budget information
    M-->>A: Municipal policy

    A->>M: Estimate public works cost
    M-->>A: Estimated cost

    A->>M: Calculate Quadratic Funding
    M->>D: Verify citizen contributions
    D-->>M: Verified contributions
    M-->>A: Funding allocation

    A->>A: Apply Policy Gate

    loop Maximum two correction attempts
        A->>A: Correct financial violations
        A->>A: Revalidate allocation
    end

    A->>P: Save interrupted checkpoint
    A->>D: Publish workflow result
    D-->>A: PENDING

    Note over A: First Python process terminates

    Auditor->>D: Authenticate with JWT
    Auditor->>D: Approve or reject result
    D-->>Auditor: Decision recorded

    Note over A: New Python process starts

    A->>P: Restore checkpoint using thread ID
    P-->>A: Restored workflow state

    A->>D: Retrieve authenticated decision
    D-->>A: APPROVED or REJECTED

    A->>A: Resume LangGraph workflow
    A->>P: Save final checkpoint

    Note over A: HUMAN_APPROVED or HUMAN_REJECTED
    Note over A: No real funds released
```

## 4. UML Activity Diagram

```mermaid
flowchart TD
    A([Start]) --> B[Load proposal and global context]
    B --> C[Activate Darja Skill]
    C --> D[Semantic analysis]
    D --> E[Deduplication]
    E --> F{Potential duplicate?}

    F -->|Yes| R[Requires human review]
    F -->|No| G[Anomaly detection]

    G --> H{Anomaly or ML error?}
    H -->|Yes| R
    H -->|No or no telemetry| I[Retrieve municipal budget]

    I --> J[Estimate project cost]
    J --> K[Activate Quadratic Funding Skill]
    K --> L[Calculate funding]
    L --> M{Policy compliant?}

    M -->|No| N{Correction possible?}
    N -->|No| R
    N -->|Yes| O[Self-correction]
    O --> M

    M -->|Yes| P[Interrupt workflow]
    P --> Q[(Save PostgreSQL checkpoint)]
    Q --> S[Publish result to Django]
    S --> T[Authenticated auditor decision]

    T --> U[Restore checkpoint]
    U --> V{Approved?}

    V -->|Yes| W[HUMAN_APPROVED]
    V -->|No| X[HUMAN_REJECTED]

    W --> Z([End])
    X --> Z
    R --> Z
```

## 5. Component Architecture

```mermaid
flowchart TB

    subgraph S1["Student 1 - Backend"]
        Django[Django REST API]
        JWT[JWT Authentication]
        BusinessDB[(Business Database)]

        Django --> JWT
        Django <--> BusinessDB
    end

    subgraph S3["Student 3 - Agentic AI"]
        Agent[LangGraph Financial Agent]
        Vote[LangGraph Voting Agent]
        MCP[BaladiyaTreasuryMCP]
        Client[DjangoAPIClient]
        Loader[SkillContextLoader]
        Darja[Darja Skill]
        Funding[Quadratic Funding Skill]
        PG[(PostgreSQL Checkpoints)]

        Agent <--> MCP
        Agent <--> PG
        Agent --> Loader
        Vote <--> MCP
        MCP --> Darja
        MCP --> Funding
        MCP --> Client
        Agent --> Client
    end

    subgraph AI["External AI Services"]
        Groq[Groq LLM]
        Whisper[Whisper Audio Transcription]
    end

    subgraph S2["Student 2 - Machine Learning"]
        ML[Isolation Forest Anomaly Detection]
        GRPC[gRPC Telemetry Service]
    end

    subgraph S4["Student 4 - Blockchain"]
        ZK[Residency Voter Skill]
        Blockchain[Smart Contract]
    end

    subgraph S5["Student 5 - Presentation Layer"]
        Dashboard[Dashboard]
        GraphQL[GraphQL API]
        SSE[SSE Events]
    end

    Client <-->|REST and JWT| Django
    Darja --> Groq
    Agent --> Whisper

    MCP -->|Direct Python integration| ML
    MCP -->|Local simulation| ZK

    GRPC -.->|Collective integration pending| ML
    ZK -.->|Real on-chain integration pending| Blockchain

    Dashboard -.->|Collective integration| GraphQL
    Dashboard -.->|Collective integration| SSE
    GraphQL -.-> Django
    SSE -.-> Agent
```

Solid connections represent implemented architectural relationships.

Dashed connections represent collective integrations that require further validation.

## 6. Validation Summary

| Validation | Result |
|---|---|
| Student 3 automated tests | 115 passed |
| Independent Django backend tests | 22 passed |
| Groq semantic analysis | Validated |
| FastMCP communication | Validated |
| Django JWT authentication | Validated |
| Financial self-correction | Validated |
| Authenticated human approval | Validated |
| PostgreSQL checkpoint restoration | Validated |
| Simulated ZK voting | Validated |
| Direct Python ML integration | Validated |
| Full collective deployment | Pending validation |

## 7. Technical Limitations

- Demonstration financial data is fictional.
- Public works reference prices are simulated.
- No actual public funds are transferred.
- The ML module is currently invoked directly from Python.
- Real cryptographic ZK verification is not demonstrated.
- PostgreSQL checkpoints and Django business records are stored independently.
- Collective gRPC, GraphQL, dashboard and blockchain integrations require further validation.

The class diagram represents the main implementation classes
and framework components. Method signatures are simplified
for architectural readability.

<!-- Baladiya-Trust - Technical responsibilities: Melek Ferjani -->
