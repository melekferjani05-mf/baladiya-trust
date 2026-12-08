# Diagrammes UML : Baladiya-Trust (Étudiant 1)

> Ces diagrammes reflètent `core/models.py` tel qu'il est dans la branche `feature/backend-auth`.

## Diagramme de classes

```mermaid
classDiagram
    class StakeholderUser {
        +String username
        +String email
        +String role
        +String governorate
        +String wallet_address
    }

    class Municipality {
        +String name
        +String governorate
        +DateTime created_at
    }

    class MunicipalBudget {
        +int fiscal_year
        +Decimal total_envelope
        +Decimal committed_amount
        +Decimal available_amount
    }

    class Proposal {
        +String title
        +String description
        +String category
        +String location
        +int quantity
        +Decimal estimated_cost
        +String status
        +DateTime created_at
    }

    class Vote {
        +DateTime created_at
    }

    class Contribution {
        +Decimal amount
        +DateTime created_at
    }

    class PublicWorkProject {
        +Decimal budget_allocated
        +String status
        +Date started_at
    }

    class Milestone {
        +String title
        +int progress_pct
        +Date due_date
        +bool completed
    }

    class AgentWorkflowResult {
        +String thread_id
        +dict parsed_proposal
        +dict funding_result
        +dict anomaly_report
        +dict policy_report
        +String human_decision
        +DateTime decided_at
        +DateTime created_at
    }

    Municipality "1" --> "0..*" MunicipalBudget : budgets
    Municipality "1" --> "0..*" Proposal : proposals
    StakeholderUser "1" --> "0..*" Proposal : author
    Proposal "1" --> "0..*" Vote : votes
    StakeholderUser "1" --> "0..*" Vote : voter
    Proposal "1" --> "0..*" Contribution : contributions
    StakeholderUser "1" --> "0..*" Contribution : contributor
    Proposal "1" --> "0..1" PublicWorkProject : project
    MunicipalBudget "0..1" --> "0..*" PublicWorkProject : projects
    PublicWorkProject "1" --> "0..*" Milestone : milestones
    Proposal "0..1" --> "0..*" AgentWorkflowResult : agent_results
    StakeholderUser "0..1" --> "0..*" AgentWorkflowResult : decided_by
```

## Diagramme de séquence : soumission d'une proposition

```mermaid
sequenceDiagram
    actor C as Citoyen
    participant API as API Django (DRF)
    participant AUTH as SimpleJWT
    participant DB as PostgreSQL

    C->>API: POST /api/auth/login/ (username, password)
    API->>AUTH: vérifier identifiants
    AUTH-->>API: access + refresh (avec role)
    API-->>C: 200 OK, jetons

    C->>API: POST /api/v1/proposals/ (Bearer access, category, status ignoré)
    API->>API: IsCitizen : vérifier le rôle
    alt rôle incorrect
        API-->>C: 403 Forbidden
    else rôle valide
        API->>DB: INSERT Proposal (author = utilisateur, status = SUBMITTED)
        DB-->>API: proposition créée
        API-->>C: 201 Created
    end
```

## Diagramme de séquence : changement de statut par un auditeur

```mermaid
sequenceDiagram
    actor A as Auditeur
    participant API as API Django (DRF)
    participant DB as PostgreSQL

    A->>API: POST /api/v1/proposals/{id}/set_status/ {status}
    API->>API: IsAuditorOrAdmin : vérifier le rôle
    alt statut invalide
        API-->>A: 400 Bad Request
    else statut valide
        API->>DB: UPDATE Proposal SET status
        API-->>A: 200 OK
    end
```

## Diagramme de séquence : vote d'un citoyen

```mermaid
sequenceDiagram
    actor C as Citoyen
    participant API as API Django (DRF)
    participant DB as PostgreSQL

    C->>API: POST /api/v1/votes/ {proposal}
    API->>API: IsCitizen : vérifier le rôle
    API->>DB: SELECT Vote existant ?
    alt déjà voté
        API-->>C: 400 Bad Request
    else premier vote
        API->>DB: INSERT Vote (voter = utilisateur)
        API-->>C: 201 Created
    end
```

## Diagramme de séquence : résultat de l'agent et décision humaine

```mermaid
sequenceDiagram
    participant AG as Agent LangGraph
    participant API as API Django (DRF)
    actor A as Auditeur
    participant DB as PostgreSQL

    AG->>API: POST /api/v1/agent-results/ (thread_id, rapports)
    API->>API: IsAgentService : vérifier le rôle
    API->>DB: INSERT AgentWorkflowResult (human_decision = PENDING)
    API-->>AG: 201 Created

    A->>API: POST /api/v1/agent-results/{id}/decide/ {human_decision}
    API->>API: IsAuditorOrAdmin : vérifier le rôle
    alt décision déjà prise
        API-->>A: 400 Bad Request
    else première décision
        API->>DB: UPDATE human_decision, decided_by, decided_at
        API->>DB: UPDATE Proposal status (si liée)
        API-->>A: 200 OK
    end

    AG->>API: GET /api/v1/agent-results/?thread_id=...
    API-->>AG: human_decision (reprise du workflow)
```

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim -->
