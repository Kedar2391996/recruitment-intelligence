# TalentIQ — Recruitment Bottleneck Intelligence & Resolution Platform

> An AI-powered recruitment operations intelligence platform that detects
> recruitment bottlenecks, investigates root causes, retrieves relevant
> business policies, recommends corrective actions, and executes approved
> actions through governed, durable workflows.

## 1. Project Overview

| Attribute | Details |
|---|---|
| Project Name | TalentIQ |
| Hackathon Theme | AI-Powered Talent & Workforce Platforms |
| Problem Statement | Recruitment Bottleneck Monitoring and Resolution |
| Primary Users | MSP Operations Managers and MSP Recruiters |
| Application Type | Multi-client AI-powered recruitment intelligence platform |
| Deployment | Railway Cloud |
| Implementation | Python, LangGraph, FastAPI, PostgreSQL, pgvector, Streamlit |

### Live Application

https://talentiq-dashboard-production.up.railway.app/

### GitHub Repository

https://github.com/Kedar2391996/recruitment-intelligence

---

## 2. Problem Statement

Enterprise recruitment programs involve multiple stakeholders, including
clients, hiring managers, Managed Service Providers (MSPs), suppliers,
recruiters and candidates.

Recruitment delays can occur at several stages:

- Requisition assignment
- Requisition distribution to suppliers
- Supplier acknowledgement
- Candidate submission
- Candidate screening
- Hiring manager review
- Interview initiation
- Interview confirmation
- Interview rescheduling
- Interview feedback

Traditional Vendor Management Systems (VMS) primarily record transactions
and recruitment activities.

Operational teams must frequently review reports, investigate delays,
identify responsible stakeholders, consult client-specific policies and
manually coordinate corrective actions.

This creates several challenges:

- Delayed identification of recruitment bottlenecks
- Reactive rather than proactive operational monitoring
- Manual investigation of root causes
- Inconsistent application of client-specific SLA policies
- Limited visibility into supplier performance
- Delayed corrective actions
- Insufficient traceability of operational decisions

TalentIQ addresses these challenges by introducing an AI-powered
intelligence and resolution layer alongside the existing VMS.

---

## 3. Proposed Solution

TalentIQ combines deterministic business rules with specialized AI agents
to monitor recruitment operations and support governed decision-making.

The platform provides:

1. Client-specific recruitment monitoring.
2. Business-hours-based SLA evaluation.
3. Reactive and proactive bottleneck detection.
4. Multi-agent root cause investigation.
5. Supplier performance and sourcing intelligence.
6. Retrieval-Augmented Generation (RAG) over client policies.
7. Evidence-backed corrective action recommendations.
8. Human approval before automated execution.
9. External API integration for approved corrective actions.
10. Persistent workflow state, execution history and auditability.

### Core Operating Principle

Detect → Investigate → Retrieve Evidence → Recommend →
Human Approval → Execute → Audit

The AI system does not independently authorize corrective actions.

Automated business actions require approval from an authorized MSP
Operations Manager and must pass deterministic pre-execution validation.

---

## 4. Business Scope

TalentIQ covers the recruitment lifecycle from requisition creation
through interview completion and hiring manager feedback.

### In Scope

- Client and supplier management
- Supplier specialization
- Requisition management
- Requisition distribution
- Supplier acknowledgement
- Candidate submission
- MSP candidate screening
- Hiring manager review
- Interview scheduling and confirmation
- Interview rescheduling
- Interview feedback
- SLA monitoring
- AI-powered investigations
- Corrective action recommendations
- Human approval and controlled execution
- Workflow and execution auditing

### Out of Scope

- Offer letter generation
- Employment contract management
- Employee onboarding
- Timesheet management
- Payroll
- Invoicing
- Background verification

### Business Assumptions

- Clients and suppliers operate in India for the demonstration.
- Client timezone and working calendars are configurable.
- Suppliers can serve multiple clients.
- Suppliers can have multiple workforce specializations.
- Recruitment SLAs can vary by client and recruitment stage.
- Additional suppliers can be considered when sourcing delays occur.
- Existing suppliers may continue submitting candidates while positions
  remain open.
- Additional sourcing must not be initiated unnecessarily when the
  bottleneck is caused by downstream screening or hiring manager delays.
- All demonstration data and business policy documents are synthetic.

---

## 5. Business Architecture

TalentIQ is designed as an intelligence layer that operates alongside
an existing Vendor Management System.

It is not intended to replace the transactional recruitment platform.

```mermaid
flowchart TD
    C[Client Organization]
    HM[Hiring Manager]
    M[MSP Operations Manager]
    R[MSP Recruiter]
    S[Staffing Suppliers]
    V[Existing Vendor Management System]
    T[TalentIQ Intelligence Platform]

    C --> HM
    C --> M
    M --> R
    R --> S

    HM --> V
    R --> V
    S --> V

    V <--> T
    M <--> T
    R <--> T
```

The existing VMS remains responsible for transactional recruitment
activities.

TalentIQ provides monitoring, investigation, policy intelligence,
recommendations, approval governance and controlled corrective actions.

For this hackathon, a dedicated Mock VMS API simulates integration with
an external enterprise recruitment platform.

The integration boundary allows the mock implementation to be replaced
with an enterprise VMS adapter in a future implementation.

---

## 6. User Roles and Access Control

The business domain contains four principal operational roles.

| Role | Business Responsibility | TalentIQ Dashboard Access |
|---|---|---|
| MSP Operations Manager | Operational oversight and corrective action approval | Yes |
| MSP Recruiter | Recruitment monitoring and investigations | Yes |
| Hiring Manager | Candidate review, interview initiation and feedback | No |
| Supplier Recruiter | Candidate sourcing, submission and interview coordination | No |

### Why Only MSP Users Have Dashboard Access

TalentIQ is an operational intelligence platform for MSP teams.

Hiring managers and supplier recruiters are represented within the
recruitment domain and participate in the underlying recruitment process
through the existing VMS.

Separate hiring manager and supplier portals are intentionally outside
the scope of this MVP.

### Authorization Model

- A user can have multiple roles.
- MSP users can access only explicitly assigned clients.
- Only authorized MSP Operations Managers can approve corrective actions.
- MSP Recruiters can monitor recruitment activities and initiate
  investigations.
- The Approval Center is restricted to authorized managers.
- Backend authorization is enforced independently of frontend navigation.
- User identity is derived from the authenticated token rather than
  trusting an actor identifier supplied by the frontend.

---

## 7. System Architecture

```mermaid
flowchart TD
    U[MSP Manager / MSP Recruiter]
    UI[Streamlit Dashboard]
    API[FastAPI Application]
    AUTH[Authentication and Client Authorization]
    MON[Recruitment and SLA Monitoring]
    LG[LangGraph Workflow Orchestrator]
    AG[Specialized AI Agents]
    RAG[Hybrid RAG Retrieval]
    HITL[Human Approval]
    VAL[Pre-Execution Validation]
    EXEC[Corrective Action Execution]
    VMS[External Mock VMS API]
    DB[(PostgreSQL + pgvector)]
    CP[(LangGraph Checkpoints)]
    LLM[OpenRouter LLM and Embedding APIs]
    SCH[APScheduler Monitoring Runner]

    U --> UI
    UI --> API
    API --> AUTH
    AUTH --> MON
    AUTH --> LG

    MON --> DB
    MON --> LG
    SCH --> MON

    LG --> AG
    AG --> LLM
    AG --> RAG
    RAG --> DB
    RAG --> LLM

    LG <--> CP
    LG --> HITL
    HITL --> VAL
    VAL --> EXEC
    EXEC --> VMS
    EXEC --> DB
    VMS --> DB
```

### Architectural Layers

| Layer | Responsibility |
|---|---|
| Presentation | Streamlit dashboard and operational views |
| API | FastAPI endpoints, authentication and authorization |
| Business Services | Recruitment rules, SLA evaluation and bottleneck detection |
| Agent Layer | Specialized AI investigation and recommendation agents |
| Workflow Layer | LangGraph orchestration, conditional routing and durable state |
| Knowledge Layer | Document ingestion, embeddings and hybrid retrieval |
| Integration Layer | External VMS communication and response validation |
| Persistence Layer | PostgreSQL business data, pgvector and workflow checkpoints |

The architecture separates deterministic business decisions from
probabilistic AI reasoning.

Business rules determine SLA breaches, authorization, action eligibility
and execution outcomes.

AI agents investigate available evidence, interpret relevant policies and
recommend appropriate corrective actions.

---

## 8. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Dependency Management | uv |
| Backend Framework | FastAPI |
| AI Workflow Orchestration | LangGraph |
| LLM Integration | LangChain / OpenRouter |
| Primary LLM | NVIDIA Nemotron 3 Ultra |
| Fallback LLM | NVIDIA Nemotron 3.5 Lightning |
| Embedding Model | NVIDIA Nemotron 3.5 Embed 1B |
| Embedding Dimensions | 1536 |
| Relational Database | PostgreSQL 17 |
| Vector Database | pgvector |
| ORM | SQLAlchemy |
| Database Driver | psycopg |
| Database Migrations | Alembic |
| Durable Checkpointing | LangGraph PostgreSQL Checkpointer |
| Frontend | Streamlit |
| Data Visualization | Plotly and Pandas |
| Document Processing | pypdf, python-docx and Markdown parsing |
| Tokenization | tiktoken |
| Scheduling | APScheduler |
| HTTP Integration | HTTPX |
| Structured Validation | Pydantic |
| Testing | pytest |
| Containerization | Docker |
| Cloud Deployment | Railway |
| Version Control | Git and GitHub |

---

## 9. Recruitment Monitoring and SLA Engine

TalentIQ implements a deterministic SLA engine rather than relying on
an LLM to calculate operational deadlines.

### SLA Configuration

SLAs are configurable by:

- Client
- Recruitment stage
- SLA duration
- Warning threshold
- Applicable business calendar

### Business Hours Calculation

The business-hours service considers:

- Client timezone
- Working days
- Business opening and closing hours
- Weekends
- Configured holidays
- Applicable requisition hold periods

SLA deadlines and overdue durations are calculated using applicable
business time rather than unrestricted calendar time.

### Supported Bottlenecks

| Bottleneck | Description |
|---|---|
| Requisition Assignment Delay | Requisition has not been assigned within SLA |
| Requisition Distribution Delay | Distribution to suppliers is delayed |
| Supplier Acknowledgement Delay | Supplier has not acknowledged a requisition |
| Candidate Submission Delay | Supplier candidate submission is overdue |
| Insufficient Suitable Candidates | Available suitable candidates do not meet demand |
| MSP Screening Delay | Candidate screening is overdue |
| Hiring Manager Review Delay | Candidate review is overdue |
| Interview Initiation Delay | Interview initiation is overdue |
| Interview Confirmation Delay | Required interview confirmation is overdue |
| Interview Rescheduling | Rescheduling requires operational attention |
| Interview Feedback Delay | Interview feedback is overdue |
| Broadcast Delivery Failure | Requisition distribution has failed |

### Severity Classification

The monitoring engine classifies bottlenecks using SLA utilization,
breach status and operational conditions.

Supported severity levels include:

- Critical
- High
- Medium
- Low

### Reactive Monitoring

Identifies existing SLA breaches and operational bottlenecks that
require attention.

### Proactive Monitoring

Identifies activities approaching SLA deadlines and supports scheduled
investigation of detected bottlenecks.

The scheduling implementation includes:

- Configurable monitoring intervals
- Investigation cooldown periods
- Bottleneck fingerprint comparison
- Duplicate investigation suppression
- Priority-based investigation selection
- Maximum investigations per monitoring cycle
- PostgreSQL advisory locking for scheduled monitoring cycles

The scheduler supports dry-run, one-time execution and continuous modes.

Continuous autonomous scheduling is not enabled in the hosted
demonstration environment.

---

## 10. Multi-Agent Architecture

TalentIQ implements four specialized AI agents orchestrated through
LangGraph.

### 10.1 Root Cause Agent

Responsibilities:

- Analyze detected recruitment bottlenecks.
- Examine recruitment pipeline information.
- Identify affected stakeholders.
- Distinguish confirmed observations from possible causes.
- Identify missing information.
- Generate an investigation summary.

The agent is instructed not to present unsupported assumptions as
confirmed root causes.

### 10.2 Supplier Intelligence Agent

Responsibilities:

- Analyze supplier performance.
- Evaluate supplier specialization.
- Review sourcing and candidate availability.
- Identify eligible additional suppliers.
- Assess whether additional sourcing is appropriate.

This agent is conditionally invoked when supplier intelligence is
relevant to the detected bottleneck.

For example, an interview confirmation delay may not require additional
supplier sourcing analysis.

### 10.3 Policy Intelligence Agent

Responsibilities:

- Retrieve applicable client-specific policy documents.
- Analyze SLA and recruitment governance requirements.
- Identify relevant policy constraints.
- Provide source-attributed policy findings.
- Identify information gaps and potential policy conflicts.

This agent uses the RAG subsystem to ground its findings in available
business policy evidence.

### 10.4 Recommendation Agent

Responsibilities:

- Consolidate root cause, supplier and policy findings.
- Generate actionable corrective recommendations.
- Distinguish automated actions from manual interventions.
- Associate recommendations with detected bottlenecks.
- Include supporting policy references.
- Identify actions requiring human approval.

Agent outputs are structured using Pydantic schemas.

Recommendations are validated before entering the approval and
execution stages.

---

## 11. LangGraph Workflow Architecture

```mermaid
flowchart TD
    A[Manual or Scheduled Trigger]
    B[Initialize Workflow]
    C[Load Recruitment Context]
    D[Detect Bottlenecks]
    E{Bottlenecks Found?}
    F[No Action Required]
    G[Root Cause Agent]
    H{Supplier Analysis Required?}
    I[Supplier Intelligence Agent]
    J[Policy Intelligence Agent]
    K[Recommendation Agent]
    L[Validate Recommendations]
    M{Automated Actions Available?}
    N[Manual Action Required]
    O[Persist State and Interrupt]
    P[Human Approval]
    Q{Any Actions Approved?}
    R[Rejected]
    S[Pre-Execution Validation]
    T[Execute Approved Actions]
    V[Evaluate Execution Results]
    W[Finalize and Audit]

    A --> B --> C --> D --> E
    E -->|No| F --> W
    E -->|Yes| G --> H
    H -->|Yes| I --> J
    H -->|No| J
    J --> K --> L --> M
    M -->|No| N --> W
    M -->|Yes| O --> P --> Q
    Q -->|No| R --> W
    Q -->|Yes| S --> T --> V --> W
```

This diagram represents the logical workflow, including the execution
service's pre-execution validation.

### Why LangGraph?

LangGraph was selected because recruitment investigations require more
than a single LLM response.

The workflow needs:

- Explicit state transitions
- Conditional agent execution
- Multi-stage investigations
- Persistent workflow state
- Human intervention
- Interruption and resumption
- Controlled execution
- Traceable workflow outcomes

LangGraph provides a stateful orchestration model suitable for these
requirements.

---

## 12. Durable Workflows and Human-in-the-Loop

Recruitment investigations may require approval minutes or hours after
the AI analysis has completed.

Keeping an HTTP request or an in-memory process active while waiting
for human approval is not reliable.

TalentIQ uses the LangGraph PostgreSQL checkpointer to persist workflow
state.

### Durable Workflow Capabilities

- Unique workflow identifiers
- Persistent investigation state
- Agent output persistence
- Workflow interruption
- Human approval and resumption
- Historical checkpoint retrieval
- Execution outcome persistence
- Workflow audit history

### Human Approval Process

1. AI agents investigate a recruitment bottleneck.
2. The recommendation agent proposes corrective actions.
3. Automated recommendations enter the approval stage.
4. LangGraph persists workflow state and interrupts execution.
5. An authorized MSP Operations Manager reviews the recommendations.
6. The manager approves or rejects individual automated actions.
7. Approval decisions and comments are recorded.
8. The workflow resumes from its persisted state.
9. Approved actions undergo fresh business validation.
10. Eligible actions are executed through the external VMS API.
11. Execution results are recorded and the workflow is finalized.

Manual recommendations remain advisory and are not automatically
executed.

### Governance Principle

Human approval is necessary but not sufficient for execution.

Business conditions may change between investigation and approval.

TalentIQ therefore revalidates current business conditions before
executing an approved recommendation.

---

## 13. Retrieval-Augmented Generation (RAG)

Recruitment policies differ across clients and may change over time.

A general-purpose language model cannot be expected to know the
applicable contractual SLA requirements or internal recruitment
procedures.

TalentIQ implements a client-scoped RAG subsystem.

### Knowledge Base

The demonstration knowledge base contains 15 synthetic policy documents
across three clients.

Each client has five document categories:

| Document | Purpose |
|---|---|
| SLA Policy | Recruitment stage SLAs and escalation rules |
| Supplier Policy | Supplier eligibility and sourcing governance |
| Screening SOP | Candidate screening and review procedures |
| Interview SOP | Interview scheduling and confirmation procedures |
| Corrective Action Policy | Approval and execution governance |

### RAG Ingestion Pipeline

```mermaid
flowchart LR
    A[PDF / DOCX / Markdown]
    B[Document Parser]
    C[Metadata and Version Processing]
    D[Token-Aware Chunking]
    E[Embedding Generation]
    F[(PostgreSQL + pgvector)]
    G[Full-Text Search Index]

    A --> B --> C --> D --> E --> F
    D --> G
```

### Document Processing

The ingestion subsystem supports:

- Markdown documents
- PDF text extraction
- DOCX text extraction
- Document metadata
- Document versioning
- Effective date filtering
- Content hashing
- Client-specific document ownership

### Chunking Strategy

- Token-aware chunking
- Target chunk size: 500 tokens
- Chunk overlap: 75 tokens
- Section and source metadata preservation

The overlap helps preserve context across chunk boundaries.

### Embedding Strategy

- Model: nvidia/nemotron-3.5-embed-1b:free
- Embedding dimensions: 1536
- Configurable batch size
- PostgreSQL pgvector storage

The initial demonstration knowledge base contains 156 knowledge chunks.

### Hybrid Retrieval

```mermaid
flowchart TD
    A[Policy Intelligence Query]
    B[Client and Effective Date Filters]
    C[Vector Similarity Search]
    D[Keyword Full-Text Search]
    E[Reciprocal Rank Fusion]
    F[Ranked Relevant Chunks]
    G[Policy Intelligence Agent]
    H[Source-Attributed Findings]

    A --> B
    B --> C
    B --> D
    C --> E
    D --> E
    E --> F --> G --> H
```

TalentIQ combines:

- Semantic vector similarity
- PostgreSQL full-text keyword retrieval
- Reciprocal Rank Fusion (RRF)
- Client-level document filtering
- Document-type filtering
- Effective date filtering
- Embedding-model compatibility filtering

Hybrid retrieval improves coverage by combining semantic relevance with
exact business terminology.

### Retrieval Resilience

When eligible embedding API failures occur, the retrieval service can
fall back to keyword-based retrieval.

This allows policy investigation to continue with reduced retrieval
capability instead of always failing completely.

### Source Attribution

Policy findings retain references to retrieved knowledge chunks and
document metadata.

The dashboard allows users to inspect supporting policy sources.

### RAG Design Objective

The implementation incorporates production-oriented RAG practices,
including ingestion, chunking, embeddings, hybrid retrieval, metadata
filtering, source attribution and fallback behavior.

A formal large-scale retrieval benchmark and production security
assessment remain future work.

---

## 14. External API Integration

TalentIQ includes a dedicated Mock VMS service that simulates an
external recruitment platform.

The integration is implemented through a separate VMS client and
business tool layer.

### Supported Automated Corrective Actions

| Action | Description |
|---|---|
| BROADCAST_ADDITIONAL_SUPPLIER | Distribute an eligible requisition to an additional supplier |
| SEND_SUPPLIER_REMINDER | Generate a supplier reminder |
| SEND_MSP_RECRUITER_REMINDER | Generate an MSP recruiter reminder |
| SEND_HIRING_MANAGER_REMINDER | Generate a hiring manager reminder |

### Supported Manual Recommendations

| Action | Description |
|---|---|
| REASSIGN_MSP_RECRUITER | Recommend operational reassignment |
| RETRY_BROADCAST_DELIVERY | Recommend investigation or retry of failed distribution |
| ESCALATE_TO_MSP_MANAGER | Recommend management escalation |
| MANUAL_INVESTIGATION | Recommend additional human investigation |

### Pre-Execution Validation

Before executing an approved action, the system validates:

- Recommendation and workflow scope
- Approval decision
- Current approver authorization
- Client status
- Requisition status
- Current bottleneck evidence
- Applicable policy availability
- Supplier eligibility
- Recipient eligibility
- Current recruitment conditions

An approved action can be blocked if its business conditions are no
longer valid.

### Execution Reliability

The execution subsystem implements:

- Persistent execution records
- Unique idempotency keys
- Execution claim and lease management
- Database row locking
- Execution attempt tracking
- Retryable and non-retryable error classification
- Bounded retry handling
- Response schema validation
- Outcome reconciliation
- Execution audit history

### Idempotency

Each executable recommendation has a unique identifier that is used
as its idempotency key.

The Mock VMS persists action outcomes and validates repeated requests.

This reduces the risk of duplicate corrective actions when a request
is retried or a response is lost.

### Unknown Execution Outcomes

A network timeout does not necessarily mean an external operation failed.

TalentIQ distinguishes uncertain outcomes from confirmed failures and
supports reconciliation through the external integration.

Automatic retry scheduling for all pending execution states remains
future work.

### Integration Boundary

The Mock VMS is a separate HTTP service, but it shares the demonstration
database with TalentIQ.

This simplifies the hackathon environment.

A production enterprise VMS integration would use independent system
ownership, dedicated credentials and appropriate external API contracts.

Notifications are simulated and persisted as mock deliveries.

No real email, SMS or supplier communication is sent.

---

## 15. Database Architecture

PostgreSQL serves as the relational database and durable persistence
foundation.

The database includes the following logical domains.

| Domain | Representative Entities |
|---|---|
| Client Management | Clients, suppliers, client-supplier associations |
| Specialization | Workforce specializations and supplier specializations |
| Identity | Users, roles, user roles and client assignments |
| Requisition Management | Requisitions, positions, broadcasts and status history |
| Candidate Management | Candidates, submissions and recruitment pipeline data |
| Interview Management | Interviews and scheduling history |
| SLA Management | SLA policies, business calendars and holidays |
| Knowledge Management | Knowledge documents and knowledge chunks |
| Corrective Actions | Executions, execution attempts and notification deliveries |
| Workflow Persistence | LangGraph checkpoints and associated state |

### Database Design Decisions

- Relational constraints enforce core business relationships.
- Unique constraints prevent duplicate master-data associations.
- Client identifiers support client-scoped data access.
- PostgreSQL transactions protect critical business updates.
- pgvector stores document embeddings alongside relational metadata.
- Alembic provides version-controlled database migrations.
- LangGraph checkpoint tables use a dedicated database schema.

### Why PostgreSQL and pgvector?

Using PostgreSQL for both relational data and vector retrieval reduces
infrastructure complexity for the MVP.

It also allows knowledge retrieval to use relational metadata filters,
document version information and client ownership alongside semantic
similarity.

---

## 16. Dashboard Features

TalentIQ provides a Streamlit-based operational dashboard.

### 16.1 Overview

- Recruitment operational metrics
- Requisition status
- SLA breach statistics
- Bottleneck severity distribution
- Priority bottlenecks
- Recent investigations

### 16.2 Requisitions

- Client-specific requisition listing
- Recruitment pipeline information
- Supplier distribution details
- Candidate progression
- Interview information
- Requisition-level bottlenecks

### 16.3 SLA Monitoring

- Reactive bottlenecks
- Proactive SLA risks
- Responsible stakeholders
- SLA deadlines and overdue durations
- Supporting operational evidence

### 16.4 AI Investigations

- Manual investigation initiation
- Historical investigation retrieval
- Agent execution status
- Root cause findings
- Supplier intelligence
- Policy intelligence
- Source-attributed recommendations

### 16.5 Approval Center

Available only to authorized MSP Operations Managers.

Features include:

- Pending approval queue
- Recommendation review
- Supporting policy evidence
- Individual approval or rejection decisions
- Decision comments
- Explicit execution authorization

### 16.6 Execution History

- Approved corrective actions
- Execution status
- Attempt history
- External API responses
- Idempotency information
- Execution outcomes

### 16.7 Audit Trail

- Workflow timeline
- Approval decisions
- LangGraph checkpoint history
- Errors and warnings

---

## 17. Security and Governance

The MVP implements the following security controls:

- Bearer-token authentication
- Active-user validation
- Role-based authorization
- Client-scoped access checks
- Manager-only approval authorization
- Backend enforcement of access restrictions
- Structured request validation
- Environment-based secret configuration
- Authenticated corrective action API requests
- Pre-execution business validation
- Persistent approval and execution audit records

### Cloud Network Design

Only the Streamlit dashboard is intended to be publicly accessible.

The backend API, Mock VMS and PostgreSQL communicate through Railway
private networking.

The public dashboard uses HTTPS.

### Security Limitations

Authentication currently uses configured static demo tokens.

Production enhancements would include:

- Enterprise SSO and OIDC integration
- Short-lived access tokens
- Credential rotation
- Rate limiting
- Stronger database-level tenant isolation
- Centralized secret management
- Comprehensive security testing

The hosted environment is a hackathon demonstration, not an
enterprise production deployment.

---

## 18. Hackathon Requirement Mapping

| Requirement | TalentIQ Implementation |
|---|---|
| LangGraph | Stateful recruitment investigation workflow |
| Multi-Agent Orchestration | Four specialized agents with conditional execution |
| Durable Workflows | PostgreSQL-backed LangGraph checkpointing |
| Human-in-the-Loop | Manager approval, interruption and workflow resumption |
| RAG Ingestion | Markdown, PDF and DOCX document processing |
| Chunking | Token-aware chunking with overlap |
| Embeddings | OpenRouter embedding API and pgvector |
| Retrieval Quality | Hybrid semantic and keyword retrieval with rank fusion |
| Source Attribution | Policy findings linked to retrieved knowledge sources |
| External Tools and APIs | Recruitment tools, knowledge tools and Mock VMS HTTP API |
| Error Handling | Validation, fallback, retries, reconciliation and audit records |
| Cloud Deployment | Four-service Railway architecture |
| User Interface | Role-aware Streamlit operational dashboard |

External integration is implemented using HTTP APIs and application
tools rather than an MCP server.

---

## 19. Repository Structure

```text
recruitment-intelligence/
|
|-- alembic/
|   |-- versions/
|   |-- env.py
|
|-- app/
|   |-- agents/
|   |-- api/
|   |   |-- routes/
|   |-- database/
|   |-- integrations/
|   |   |-- vms/
|   |-- llm/
|   |-- rag/
|   |-- repositories/
|   |-- scheduler/
|   |-- schemas/
|   |-- services/
|   |-- tools/
|   |-- workflows/
|   |-- config.py
|
|-- dashboard/
|   |-- components/
|   |-- views/
|   |-- api_client.py
|   |-- authentication.py
|   |-- main.py
|   |-- styles.py
|
|-- knowledge_base/
|   |-- CL001/
|   |-- CL002/
|   |-- CL003/
|   |-- manifest.json
|
|-- mock_vms/
|   |-- main.py
|   |-- schemas.py
|   |-- write_service.py
|
|-- scripts/
|   |-- seed_master_data.py
|   |-- seed_requisition_data.py
|   |-- seed_recruitment_workflow_data.py
|   |-- setup_checkpoints.py
|   |-- ingest_knowledge_base.py
|   |-- integration and component tests
|
|-- tests/
|   |-- test_bottleneck_service.py
|   |-- test_business_hours.py
|   |-- test_sla_service.py
|
|-- .streamlit/
|-- Dockerfile
|-- docker-compose.yml
|-- alembic.ini
|-- pyproject.toml
|-- uv.lock
|-- README.md
```

---

## 20. Local Development Setup

### Prerequisites

Install the following:

- Git
- Python 3.12
- uv
- Docker
- An OpenRouter account and API key

### Step 1: Clone the Repository

```bash
git clone https://github.com/Kedar2391996/recruitment-intelligence.git
cd recruitment-intelligence
```

Repository access is required if the repository is private.

### Step 2: Install Dependencies

```bash
uv sync --locked
```

### Step 3: Configure Environment Variables

Create a `.env` file in the project root.

The following configuration is an example for local development.

Replace all placeholder values before starting the application.

```dotenv
POSTGRES_DB=recruitment_db
POSTGRES_USER=recruitment_user
POSTGRES_PASSWORD=YOUR_LOCAL_DATABASE_PASSWORD

DATABASE_URL=postgresql+psycopg://recruitment_user:YOUR_LOCAL_DATABASE_PASSWORD@localhost:5432/recruitment_db

LANGGRAPH_CHECKPOINT_DB_URL=postgresql://recruitment_user:YOUR_LOCAL_DATABASE_PASSWORD@localhost:5432/recruitment_db?options=-c%20search_path%3Dlanggraph

OPENROUTER_API_KEY=YOUR_OPENROUTER_API_KEY
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

OPENROUTER_EMBEDDING_MODEL=nvidia/nemotron-3.5-embed-1b:free
OPENROUTER_EMBEDDING_DIMENSIONS=1536
OPENROUTER_EMBEDDING_BATCH_SIZE=64

OPENROUTER_LLM_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free
OPENROUTER_LLM_FALLBACK_MODELS=nvidia/nemotron-3.5-lightning:free
OPENROUTER_LLM_TEMPERATURE=0.1
OPENROUTER_LLM_MAX_TOKENS=8192
OPENROUTER_LLM_TIMEOUT=90

MOCK_VMS_API_KEY=YOUR_MOCK_VMS_API_KEY

API_USER_TOKENS={"1":"REPLACE_WITH_UNIQUE_MANAGER_TOKEN","3":"REPLACE_WITH_UNIQUE_RECRUITER_TOKEN"}

VMS_API_BASE_URL=http://127.0.0.1:8001
RECRUITMENT_API_BASE_URL=http://127.0.0.1:8000
```

Generate secure random tokens using:

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Generate a different token for each configured user and the Mock VMS.

User tokens must contain at least 32 characters.

Database passwords containing reserved URL characters must be
URL-encoded in the connection strings.

The `.env` file must never be committed to GitHub.

OpenRouter model availability and rate limits depend on the external
provider.

### Step 4: Start PostgreSQL

```bash
docker compose up -d
```

Verify that the database container is running:

```bash
docker ps
```

### Step 5: Apply Database Migrations

```bash
uv run alembic upgrade head
```

Verify the migration state:

```bash
uv run alembic current
uv run alembic check
```

### Step 6: Seed Demonstration Data

For a newly initialized local database, run the seed scripts in order:

```bash
uv run python -m scripts.seed_master_data
uv run python -m scripts.seed_requisition_data
uv run python -m scripts.seed_recruitment_workflow_data
```

These scripts populate the demonstration client, supplier, user,
requisition and recruitment workflow data.

Use a fresh demonstration database and inspect script output before
re-running seed operations against an existing database.

### Step 7: Initialize LangGraph Checkpointing

```bash
uv run python -m scripts.setup_checkpoints
```

This initializes the persistent workflow checkpoint infrastructure.

### Step 8: Ingest Knowledge Documents

The synthetic policy documents are included in the repository.

```bash
uv run python -m scripts.ingest_knowledge_base
```

A valid OpenRouter API key and available embedding model are required.

### Step 9: Start the Mock VMS API

Open a separate terminal:

```bash
uv run uvicorn mock_vms.main:app --host 127.0.0.1 --port 8001
```

Health endpoint:

http://127.0.0.1:8001/health

### Step 10: Start the TalentIQ Backend

Open a separate terminal:

```bash
uv run uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Health endpoint:

http://127.0.0.1:8000/health

Swagger API documentation:

http://127.0.0.1:8000/docs

### Step 11: Start the Streamlit Dashboard

Open a separate terminal:

```bash
uv run streamlit run dashboard/main.py --server.address 127.0.0.1 --server.port 8501
```

Open:

http://127.0.0.1:8501

Use the configured manager or recruiter token to sign in.

### Step 12: Optional Scheduled Monitoring

Run a non-executing monitoring preview:

```bash
uv run python -m app.scheduler.monitoring_scheduler --dry-run
```

Run one live monitoring cycle:

```bash
uv run python -m app.scheduler.monitoring_scheduler --once
```

Run continuous monitoring:

```bash
uv run python -m app.scheduler.monitoring_scheduler --continuous --interval-minutes 5 --cooldown-minutes 30 --max-investigations 2
```

Live monitoring can create persistent AI investigations and consume
external API quota.

Continuous mode should be used only in a controlled environment.

Corrective actions remain subject to human approval.

---

## 21. Cloud Deployment

TalentIQ is deployed on Railway using four services.

```mermaid
flowchart TD
    U[Evaluator / Browser]

    subgraph Railway Cloud
        UI[talentiq-dashboard]
        API[talentiq-api]
        VMS[talentiq-mock-vms]
        DB[(talentiq-postgres)]
        VOL[Persistent pgvector Volume]

        UI --> API
        API --> VMS
        API --> DB
        VMS --> DB
        DB --- VOL
    end

    OR[OpenRouter External AI APIs]

    U -->|HTTPS| UI
    API --> OR
```

### Railway Services

| Service | Responsibility | Port |
|---|---|---|
| talentiq-dashboard | Streamlit user interface | 8501 |
| talentiq-api | FastAPI and LangGraph | 8000 |
| talentiq-mock-vms | Simulated external recruitment API | 8001 |
| talentiq-postgres | PostgreSQL and pgvector | 5432 |

### Deployment Configuration

- GitHub-backed application deployment
- Shared application Dockerfile
- Service-specific startup commands
- Environment-based configuration
- Private service networking
- Persistent PostgreSQL storage
- Public HTTPS dashboard

### Backend Start Command

```bash
uv run uvicorn app.api.main:app --host 0.0.0.0 --port 8000
```

### Mock VMS Start Command

```bash
uv run uvicorn mock_vms.main:app --host 0.0.0.0 --port 8001
```

### Dashboard Start Command

```bash
uv run streamlit run dashboard/main.py --server.address 0.0.0.0 --server.port 8501
```

### Database Service

The database uses PostgreSQL 17 with the pgvector extension and
persistent storage.

The hosted database was populated using the synthetic demonstration
database, including knowledge embeddings and existing workflow history.

### Deployment Verification

The following checks were successfully performed:

- FastAPI health endpoint
- Mock VMS health endpoint
- Streamlit health endpoint
- Dashboard-to-backend communication
- Backend-to-Mock-VMS communication
- PostgreSQL connectivity
- Retrieval of 12 demonstration requisitions
- Retrieval of persisted LangGraph checkpoints
- Public dashboard authentication
- Manager and recruiter role-specific navigation
- Historical investigation retrieval
- Fresh AI investigation in the cloud
- Source-attributed policy intelligence results

The live environment depends on Railway service availability, available
hosting credits and OpenRouter API availability.

---

## 22. Demonstration Dataset

The platform uses synthetic enterprise recruitment data.

### Clients

| Code | Client |
|---|---|
| CL001 | Bharat Engineering Technologies |
| CL002 | Nexora Digital Solutions |
| CL003 | Vertex Automotive Systems |

### Suppliers

| Code | Supplier |
|---|---|
| SUP001 | Apex Workforce Solutions |
| SUP002 | TalentBridge Staffing |
| SUP003 | Precision Engineering Resources |
| SUP004 | TechNova Recruitment |
| SUP005 | Innovate Talent Solutions |

### Dataset Summary

| Entity | Count |
|---|---:|
| Clients | 3 |
| Suppliers | 5 |
| Workforce Specializations | 6 |
| Users | 16 |
| Requisitions | 12 |
| Open Requisitions | 10 |
| Recruitment Positions | 34 |
| Policy Documents | 15 |
| Initial Knowledge Chunks | 156 |

The dataset contains recruitment scenarios involving supplier delays,
candidate shortages, screening delays, interview delays and failed
requisition distribution.

---

## 23. Live Demo and Evaluator Access

### Application URL

https://talentiq-dashboard-production.up.railway.app/

### Demonstration Accounts

| User | Role | Assigned Clients |
|---|---|---|
| Amit Deshmukh | MSP Operations Manager | CL001, CL002, CL003 |
| Rahul Patil | MSP Recruiter | CL001, CL002 |

### Authentication

### Demo Credentials and Login Instructions

The following demonstration accounts are available for
hackathon evaluators to explore the TalentIQ platform.

#### Account 1 — MSP Operations Manager

| Attribute | Details |
|---|---|
| Name | Amit Deshmukh |
| User ID | 1 |
| Role | MSP Operations Manager |
| Access Token | `8J7LF7Af4xbjKPveUqqmgGO-HO3XNEjc2c-QRgwNKYg` |
| Client Access | CL001, CL002, CL003 |
| Approval Permission | Yes |

#### Account 2 — MSP Recruiter

| Attribute | Details |
|---|---|
| Name | Rahul Patil |
| User ID | 3 |
| Role | MSP Recruiter |
| Access Token | `9aKQwIe7OczaZ2R1AjSEhHUD_Q2tsIw6Si4tld5rAcM` |
| Client Access | CL001, CL002 |
| Approval Permission | No |

### How to Access the Application

1. Open the [TalentIQ Live Dashboard](https://talentiq-dashboard-production.up.railway.app/).
2. Copy the access token for the desired demonstration account.
3. Paste the token into the dashboard login field.
4. Sign in.
5. Select an assigned client workspace from the sidebar.
6. Explore the available operational and AI intelligence features.

### Recommended Account for Evaluation

Use the MSP Operations Manager account to experience the complete
end-to-end workflow, including:

- Recruitment monitoring
- SLA breach detection
- Multi-agent AI investigations
- RAG-based policy intelligence
- Corrective action recommendations
- Human-in-the-loop approval
- Automated corrective action execution
- Execution history
- Workflow audit trail

Use the MSP Recruiter account to verify role-based access
restrictions and client-level authorization.

### Why Hiring Manager and Supplier Accounts Are Not Provided

TalentIQ operates as an AI-powered intelligence layer alongside
an existing Vendor Management System (VMS).

Hiring Managers and Supplier Recruiters participate in the
underlying recruitment lifecycle through the VMS.

TalentIQ is specifically designed for MSP operational teams.
Separate Hiring Manager and Supplier Recruiter portals are
outside the scope of this MVP.

### Demonstration Environment Disclaimer

- All recruitment data and policy documents are synthetic.
- These credentials are provided for hackathon evaluation.
- Corrective actions are executed through a Mock VMS API.
- No real emails or supplier notifications are sent.
- Human approval is required before automated corrective actions.
- The hosted demonstration environment is shared.
- The application is not intended for production use.

No infrastructure credentials are required to access the
TalentIQ dashboard.

### Recruiter Demonstration

The MSP Recruiter can:

- View assigned client workspaces.
- Review requisitions and recruitment pipelines.
- Monitor SLA breaches.
- Initiate AI investigations.
- Review policy evidence and recommendations.
- Inspect execution history and audit information.

The recruiter cannot approve automated corrective actions.

### Recommended Demonstration Scenarios

#### Scenario 1: Recruitment Monitoring

Client: Bharat Engineering Technologies

Navigate to Overview and SLA Monitoring to inspect recruitment
bottlenecks, SLA breaches and responsible stakeholders.

#### Scenario 2: Multi-Agent Investigation

Client: Bharat Engineering Technologies

Requisition: REQ0001 — Mechanical Design Engineer

A fresh cloud investigation was successfully performed on this
requisition.

Observed results:

- One detected bottleneck
- Three completed AI agents
- Supplier Intelligence Agent conditionally skipped
- Two corrective recommendations
- Five policy findings
- Five attributed policy sources
- Three retrieval queries
- Manual Action Required outcome

This scenario demonstrates conditional orchestration, policy-grounded
reasoning and the distinction between manual and automated actions.

#### Scenario 3: Human Approval

Client: Nexora Digital Solutions

Requisition: REQ0005

Review the scheduled investigation through the Approval Center or
historical investigation view.

This scenario demonstrates the durable approval workflow and
human-in-the-loop governance.

If the pending approval has already been processed, its historical
workflow and decisions remain available for review.

#### Scenario 4: Corrective Action Execution

Client: Bharat Engineering Technologies

Requisition: REQ0003

Review the completed investigation and its execution history.

The demonstrated corrective action is an MSP recruiter reminder.

The execution record includes:

- Approved recommendation
- Successful execution status
- Mock VMS response
- Notification delivery record
- Idempotency key
- Execution audit information

#### Scenario 5: Role-Based Access

Sign in using the recruiter account.

Verify that:

- Only assigned clients are available.
- Recruitment monitoring and investigations are accessible.
- The Approval Center is unavailable.

---

## 24. Testing and Validation

TalentIQ was validated incrementally throughout development.

### Automated Regression Testing

Run:

```bash
uv run pytest -q
```

Latest successful local regression result:

```text
61 passed
```

The regression suite covers deterministic business logic and execution
claim behavior.

Some database-backed tests require the seeded demonstration database.

### Additional Component and Integration Testing

The repository includes dedicated test scripts for:

- Business-hours calculations
- SLA evaluation
- Bottleneck detection
- Workforce tools
- Recruitment intelligence tools
- Document processing
- Embedding generation
- Knowledge retrieval
- Retrieval fallback
- LLM integration
- Root cause investigation
- Supplier intelligence
- Policy intelligence
- Recommendation generation
- Multi-agent orchestration
- Human-in-the-loop workflows
- API integration
- Execution claim behavior

### Functional Validation

The following capabilities were exercised during development:

- Client-specific SLA monitoring
- Business-hours-based deadline calculation
- Multi-agent investigations
- Conditional agent routing
- Hybrid knowledge retrieval
- Policy source attribution
- Workflow checkpoint persistence
- Human approval and rejection
- Approved corrective action execution
- Duplicate action protection
- External API error handling
- Execution outcome reconciliation
- Client-scoped access restrictions
- Scheduled investigation initiation
- Public cloud dashboard access
- Fresh cloud AI investigation

### Validation Boundaries

The 61 passing tests represent the latest local pytest regression run.

They do not represent a comprehensive production load, penetration,
concurrency or disaster-recovery test suite.

Historical execution records were successfully retrieved from the cloud.
Fresh cloud approval-to-execution validation is a separate demonstration
check.

---

## 25. Key Architectural Decisions

| Decision | Rationale |
|---|---|
| Intelligence layer alongside VMS | Avoid rebuilding an existing transactional recruitment platform |
| Deterministic SLA engine | Ensure consistent business-rule calculations |
| Specialized AI agents | Separate investigation responsibilities and improve maintainability |
| Conditional agent routing | Avoid unnecessary LLM calls |
| LangGraph orchestration | Support stateful and interruptible workflows |
| PostgreSQL checkpointing | Persist investigation state across requests and restarts |
| Human approval | Maintain operational accountability |
| Fresh pre-execution validation | Prevent execution of stale or invalid recommendations |
| Hybrid RAG retrieval | Combine semantic relevance and exact policy terminology |
| Client-scoped retrieval | Reduce cross-client policy contamination |
| Structured AI outputs | Enable validation and controlled downstream processing |
| Separate Mock VMS API | Demonstrate an external integration boundary |
| Idempotency keys | Reduce duplicate corrective action execution |
| Streamlit frontend | Deliver an interactive MVP within the hackathon timeline |
| Railway deployment | Provide an accessible hosted demonstration |
| Synthetic data | Avoid exposing real enterprise recruitment information |

---

## 26. Current Limitations

TalentIQ is a functional hackathon MVP.

The following limitations are acknowledged:

1. The external VMS integration is simulated.
2. Notifications are recorded as mock deliveries rather than sent
   through real communication channels.
3. Static token authentication is used instead of enterprise SSO.
4. Continuous live monitoring is not enabled in the hosted environment.
5. External free-tier AI models may experience rate limits, latency
   or availability changes.
6. AI-generated findings may contain interpretation or presentation
   inaccuracies and require human review.
7. PDF ingestion does not include comprehensive OCR for scanned
   documents.
8. Formal retrieval quality benchmarking remains future work.
9. Large-scale multi-tenant performance testing remains pending.
10. Workflow listing currently uses a bounded checkpoint-based
    retrieval approach rather than a dedicated workflow registry.
11. Full concurrent workflow and execution recovery testing remains
    pending.
12. Automatic retry scheduling for pending execution outcomes is
    not fully integrated.
13. Successful corrective action execution does not independently
    prove that the underlying recruitment bottleneck has been resolved.
14. Event-driven VMS webhook integration is not implemented.
15. Production-grade credential lifecycle management remains pending.

These limitations define the boundary between the demonstrated MVP
and a future enterprise production implementation.

---

## 27. Future Enhancements

- Integration with enterprise VMS platforms
- Event-driven recruitment monitoring
- Enterprise SSO and identity federation
- Automated credential lifecycle management
- Dedicated workflow registry and scalable pagination
- Distributed background execution workers
- Continuous cloud monitoring service
- Automated execution retry and recovery orchestration
- Real email and collaboration platform integrations
- Advanced supplier performance analytics
- Historical bottleneck prediction
- Formal RAG evaluation and retrieval benchmarks
- LLM observability and cost monitoring
- Corrective action effectiveness measurement
- Automated post-execution bottleneck reassessment
- Enterprise security and performance validation

---

## 28. Business Value

TalentIQ demonstrates how AI can support recruitment operations beyond
traditional reporting and transactional tracking.

The proposed business benefits include:

- Earlier detection of recruitment delays
- Reduced manual investigation effort
- Improved SLA visibility
- More consistent application of client-specific policies
- Better supplier sourcing decisions
- Evidence-backed operational recommendations
- Controlled corrective action execution
- Improved accountability and auditability

These are intended business benefits. Quantitative improvements have
not yet been measured in a real enterprise recruitment program.

---

## 29. Conclusion

TalentIQ demonstrates a governed AI-powered recruitment intelligence
platform that combines:

- Deterministic business rules
- Multi-agent AI orchestration
- Client-specific Retrieval-Augmented Generation
- Durable LangGraph workflows
- Human-in-the-loop governance
- External API integration
- Controlled corrective action execution
- Persistent auditability

Rather than allowing an AI model to independently make operational
changes, TalentIQ separates investigation, recommendation,
authorization and execution.

This approach demonstrates how agentic AI can be integrated into
enterprise recruitment operations while maintaining human oversight,
business-rule enforcement and traceability.

---

## 30. Author

Kedar Ashtekar

Software Engineer | AI Engineering

Developed as part of the AI Engineering Hackathon.

---

**TalentIQ — From recruitment bottleneck detection to governed resolution.**