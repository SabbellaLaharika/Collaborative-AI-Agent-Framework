# Collaborative AI Agent Orchestration Framework with LangGraph

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-FF6F00.svg?logo=langchain&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![Celery](https://img.shields.io/badge/Celery-Async--Worker-37814A.svg?logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-Cache%20%26%20PubSub-DC382D.svg?logo=redis&logoColor=white)](https://redis.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)

An enterprise-ready, asynchronous multi-agent orchestration backend where specialized AI agents (`ResearchAgent` and `WritingAgent`) collaborate using **LangGraph**, **FastAPI**, **Celery**, **PostgreSQL**, **Redis**, and **WebSockets**. Features native **Human-in-the-Loop (HITL)** governance, ephemeral Redis scratchpad workspaces, and automated fault-tolerant tool retries.

---

## 🎥 Project Demo

[![Watch the Collaborative AI Agent Framework Demo on YouTube](https://img.youtube.com/vi/izWjtYcSCdQ/maxresdefault.jpg)](https://youtu.be/izWjtYcSCdQ)

---

## 📌 Executive Summary & Purpose

In production systems, multi-step LLM operations cannot run synchronously inside HTTP request cycles due to API timeouts, unpredictable LLM latencies, and the risk of unrecoverable failures.

This framework implements an **asynchronous, distributed, event-driven architecture**:
1. **Fast Ingestion (<500ms)**: FastAPI accepts task prompts, records pending state in PostgreSQL, and enqueues background jobs via Celery before immediately returning an HTTP `202 Accepted` response.
2. **Stateful Multi-Agent Orchestration**: LangGraph coordinates specialized agents through directed graph transitions.
3. **Decoupled Ephemeral Storage**: Intermediate research artifacts are shared via an ephemeral Redis scratchpad (`task:<task_id>:workspace`), keeping the primary PostgreSQL database uncluttered.
4. **Human-in-the-Loop (HITL) Checkpoints**: The workflow pauses automatically after draft synthesis (`AWAITING_APPROVAL`) and resumes seamlessly upon operator approval (`POST /api/v1/tasks/{id}/approve`).
5. **Real-Time Streaming**: Redis Pub/Sub channels push live state transitions to connected WebSocket clients (`/ws/tasks/{task_id}`) without database polling.
6. **Fault Tolerance**: Transient external tool errors are caught and automatically retried using Tenacity with structured audit logging.

---

## 🌐 Real-World Applications

Where this collaborative multi-agent workflow is used in practice:

* **🏗️ Tech Stack & Tool Comparisons**: When an engineering team needs to choose between two technologies (like *pgvector vs. Pinecone*), the agents gather benchmarks and draft a comparison report. The lead engineer reviews and approves it before making a decision.
* **📊 Competitor & Market Research**: Agents search the web for competitor product updates and pricing changes, then write an executive summary. Product managers review the findings before sharing them with leadership.
* **🛡️ Security Advisory Summaries**: When a software vulnerability is discovered, the agents collect patch notes and draft a step-by-step fix guide. The security team reviews and approves the plan before applying fixes.
* **📋 Company Policy & Compliance Updates**: When new industry rules or privacy laws are announced, agents research the requirements and draft a checklist. Management reviews and signs off on the checklist before rolling it out.
* **✍️ Technical Blog Posts & Tutorials**: Engineering teams use agents to research API docs and draft technical comparison articles. A senior developer reviews and polishes the draft before it gets published.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    %% Custom Semantic Styling Definitions
    classDef clientStyle fill:#E3F2FD,stroke:#1E88E5,stroke-width:2px,color:#0D47A1,font-weight:600;
    classDef apiStyle fill:#E0F7FA,stroke:#00ACC1,stroke-width:2px,color:#006064,font-weight:600;
    classDef redisStyle fill:#FFE0B2,stroke:#FB8C00,stroke-width:2px,color:#E65100,font-weight:600;
    classDef celeryStyle fill:#EDE7F6,stroke:#7E57C2,stroke-width:2px,color:#311B92,font-weight:600;
    classDef agentStyle fill:#E8EAF6,stroke:#3F51B5,stroke-width:2px,color:#1A237E,font-weight:600;
    classDef hitlStyle fill:#FCE4EC,stroke:#D81B60,stroke-width:2px,color:#880E4F,font-weight:600;
    classDef dbStyle fill:#E8F5E9,stroke:#43A047,stroke-width:2px,color:#1B5E20,font-weight:600;

    subgraph Clients[" 👤 Clients & Consumers "]
        RestClient["🌐 REST Client<br/>(cURL / Frontend UI)"]:::clientStyle
        WSClient["⚡ WebSocket Client<br/>(Real-Time Browser Client)"]:::clientStyle
    end

    subgraph Gateway[" 🚀 FastAPI Gateway (Port 8000) "]
        TaskEndpoint["📥 POST /api/v1/tasks<br/>(Immediate 202 Accepted in under 500ms)"]:::apiStyle
        ApproveEndpoint["✅ POST /api/v1/tasks/{id}/approve<br/>(HITL Resumption)"]:::apiStyle
        WSEndpoint["📡 ws://.../ws/tasks/{id}<br/>(Status Stream)"]:::apiStyle
    end

    subgraph Broker[" ⚡ Redis (Multi-Role Engine) "]
        CeleryQueue[("📦 Celery Task Queue<br/>(DB 1: Broker / DB 2: Backend)")]:::redisStyle
        PubSubChannel[("📢 Redis Pub/Sub Channel<br/>task:{id}:status")]:::redisStyle
        EphemeralWorkspace[("📝 Redis Ephemeral Workspace<br/>task:{id}:workspace")]:::redisStyle
    end

    subgraph AsyncWorker[" ⚙️ Celery Distributed Worker Engine "]
        WorkerTask["🔄 run_agent_workflow / resume_agent_workflow"]:::celeryStyle
        subgraph LangGraphEngine[" 🧠 LangGraph StateGraph Engine "]
            ResearchAgent["🔍 ResearchAgent Node<br/>(Web Search Tool + Tenacity Retry)"]:::agentStyle
            WritingAgent["✍️ WritingAgent Node<br/>(Report Synthesis)"]:::agentStyle
            ApprovalGate{"⏸️ Human Approval Checkpoint<br/>(AWAITING_APPROVAL)"}:::hitlStyle
        end
    end

    subgraph Database[" 🗄️ PostgreSQL 15 (System of Record) "]
        TasksTable[("📊 tasks Table<br/>id, prompt, status, result, agent_logs")]:::dbStyle
    end

    RestClient -->|"Submit Prompt"| TaskEndpoint
    RestClient -->|"Approve Task"| ApproveEndpoint
    WSClient <-->|"Subscribe / Stream"| WSEndpoint

    TaskEndpoint -->|"1. Record PENDING"| TasksTable
    TaskEndpoint -->|"2. Dispatch Task"| CeleryQueue
    ApproveEndpoint -->|"Update RESUMED & Dispatch"| CeleryQueue

    CeleryQueue -->|"Pull Job"| WorkerTask
    WorkerTask -->|"Orchestrate"| LangGraphEngine

    ResearchAgent -->|"Write Findings"| EphemeralWorkspace
    EphemeralWorkspace -->|"Read Findings"| WritingAgent
    ResearchAgent -->|"Pass State"| WritingAgent
    WritingAgent -->|"Pause Execution"| ApprovalGate

    WorkerTask -->|"Publish Status Events"| PubSubChannel
    PubSubChannel -->|"Push Status Frames"| WSEndpoint
    WorkerTask -->|"Update Status, Result, Logs"| TasksTable
```

---

## 🔄 Multi-Agent Workflow & StateGraph

```mermaid
flowchart TD
    %% Custom Styling Definitions
    classDef startEnd fill:#ECEFF1,stroke:#607D8B,stroke-width:2px,color:#263238,font-weight:600;
    classDef researchStyle fill:#E3F2FD,stroke:#1E88E5,stroke-width:2px,color:#0D47A1,font-weight:600;
    classDef redisStyle fill:#FFE0B2,stroke:#FB8C00,stroke-width:2px,color:#E65100,font-weight:600;
    classDef writingStyle fill:#EDE7F6,stroke:#7E57C2,stroke-width:2px,color:#311B92,font-weight:600;
    classDef hitlStyle fill:#FCE4EC,stroke:#D81B60,stroke-width:2px,color:#880E4F,font-weight:600;
    classDef successStyle fill:#E8F5E9,stroke:#43A047,stroke-width:2px,color:#1B5E20,font-weight:600;

    StartNode(["🚀 START: Task Queued"]):::startEnd
    ResearchNode["🔍 1. ResearchAgent Node<br/>• Executes simulated search tool<br/>• Tenacity auto-retry on flakiness<br/>• Status: RUNNING"]:::researchStyle
    RedisScratchpad[("📝 Redis Ephemeral Workspace<br/>Key: task:{task_id}:workspace<br/>• Decouples heavy intermediate state")]:::redisStyle
    WritingNode["✍️ 2. WritingAgent Node<br/>• Reads findings from Redis<br/>• Synthesizes draft comparison summary<br/>• Status: AWAITING_APPROVAL"]:::writingStyle
    ApprovalGate{"⏸️ 3. Human Approval Gate<br/>• Pauses Celery execution<br/>• Broadcasts Pub/Sub event"}:::hitlStyle
    HumanAction["🧑‍💼 Human Operator Intervention<br/>POST /api/v1/tasks/{id}/approve<br/>{ approved: true, feedback: '...' }"]:::hitlStyle
    ResumeNode["🔄 4. Resumption Task<br/>• Rehydrates state from Redis & Postgres<br/>• Status: RESUMED"]:::writingStyle
    FinalizeNode["💾 5. Finalize & Persist<br/>• Commits final_result & agent_logs<br/>• Status: COMPLETED"]:::successStyle
    EndNode(["🏁 END: Final Summary Stored"]):::startEnd

    StartNode --> ResearchNode
    ResearchNode -->|"Writes raw findings"| RedisScratchpad
    RedisScratchpad -->|"Reads findings"| WritingNode
    ResearchNode -->|"Passes state"| WritingNode
    WritingNode --> ApprovalGate
    ApprovalGate -->|"Workflow Paused"| HumanAction
    HumanAction -->|"Approval Granted"| ResumeNode
    ResumeNode --> FinalizeNode
    FinalizeNode --> EndNode
```

### Specialized Agents:
1. **`ResearchAgent`**: Executes domain research using live LLM or search tools with automated retry resilience (`@retry`). Writes synthesized research directly to the Redis ephemeral workspace.
2. **`WritingAgent`**: Reads structured findings from Redis workspace, invokes the synthesis engine, drafts an executive technical comparison, and sets the workflow state to `AWAITING_APPROVAL`.
3. **`ApprovalGate (HITL)`**: Enforces human governance. The Celery worker pauses execution until a human operator sends an approval payload.

---

## 🧑‍💻 Human-in-the-Loop (HITL) Lifecycle

```mermaid
sequenceDiagram
    autonumber
    box #E3F2FD Frontend and Ingestion
    actor Client as 🌐 Client / UI
    participant API as 🚀 FastAPI Gateway
    end
    box #EDE7F6 Async Processing Engine
    participant Celery as ⚙️ Celery Worker
    participant Graph as 🧠 LangGraph Engine
    end
    box #FFE0B2 Ephemeral Cache and PubSub
    participant Redis as ⚡ Redis (Workspace & PubSub)
    end
    box #E8F5E9 Persistent Storage
    participant DB as 🗄️ PostgreSQL 15
    end

    Client->>API: POST /api/v1/tasks (Prompt Payload)
    API->>DB: INSERT Task (status PENDING)
    API->>Celery: run_agent_workflow.delay(task_id)
    API-->>Client: 202 Accepted (Task ID returned in under 500ms)

    Celery->>DB: UPDATE Task (status RUNNING)
    Celery->>Redis: Publish status RUNNING to task status channel
    Celery->>Graph: invoke(initial_state)
    Graph->>Redis: Write research findings to task workspace
    Graph->>Redis: Read findings for WritingAgent
    Graph-->>Celery: Paused at AWAITING_APPROVAL checkpoint
    Celery->>DB: UPDATE Task (status AWAITING_APPROVAL, agent_logs)
    Celery->>Redis: Publish status AWAITING_APPROVAL

    Note over Client,API: 🧑‍💼 Human reviews intermediate draft
    Client->>API: POST /api/v1/tasks/{id}/approve (approved=true)
    API->>DB: UPDATE Task (status RESUMED)
    API->>Celery: resume_agent_workflow.delay(task_id)
    API-->>Client: 200 OK (status RESUMED)

    Celery->>Graph: invoke(resume_state)
    Graph-->>Celery: Final Result Generated
    Celery->>DB: UPDATE Task (status COMPLETED, result, agent_logs)
    Celery->>Redis: Publish status COMPLETED
```

---

## 🛡️ Fault Tolerance & Resilient Tool Retries

```mermaid
flowchart TD
    %% Custom Styling Definitions
    classDef startStyle fill:#E3F2FD,stroke:#1E88E5,stroke-width:2px,color:#0D47A1,font-weight:600;
    classDef checkStyle fill:#FFF8E1,stroke:#FFA000,stroke-width:2px,color:#FF6F00,font-weight:600;
    classDef errorStyle fill:#FFEBEE,stroke:#E53935,stroke-width:2px,color:#B71C1C,font-weight:600;
    classDef retryStyle fill:#F3E5F5,stroke:#8E24AA,stroke-width:2px,color:#4A148C,font-weight:600;
    classDef successStyle fill:#E8F5E9,stroke:#43A047,stroke-width:2px,color:#1B5E20,font-weight:600;

    StartTool["🔧 Tool Invoked: simulated_search_tool(query)"]:::startStyle
    CheckFlaky{"Is query == '__FLAKY_TEST__'?"}:::checkStyle
    CheckAttempt{"Attempt count == 0?"}:::checkStyle
    RaiseTimeout["⚠️ Raise Exception:<br/>Simulated Transient Network Timeout"]:::errorStyle
    LogFailure["📝 Log Failure Event to logs/agent_activity.log<br/>(Machine-Readable NDJSON)"]:::errorStyle
    TenacityIntercept["🛡️ @retry Decorator Catches Exception<br/>(Fixed Backoff Wait 100ms)"]:::retryStyle
    RetryAttempt["🔄 Execute Attempt 2 (Auto-Retry)"]:::retryStyle
    NormalExec["⚡ Normal Search Execution<br/>(Standard Query Processing)"]:::successStyle
    LogSuccess["📝 Log Recovery Event to logs/agent_activity.log<br/>(Attempt 2 Success)"]:::successStyle
    ReturnPayload["✅ Return Research Results Payload to LangGraph<br/>(Workflow Recovers Without Failing)"]:::successStyle

    StartTool --> CheckFlaky
    CheckFlaky -->|"No (Standard Query)"| NormalExec
    CheckFlaky -->|"Yes"| CheckAttempt
    CheckAttempt -->|"Yes (First Attempt)"| RaiseTimeout
    RaiseTimeout --> LogFailure
    LogFailure --> TenacityIntercept
    TenacityIntercept --> RetryAttempt
    RetryAttempt --> LogSuccess
    LogSuccess --> ReturnPayload
    NormalExec --> ReturnPayload
```

External APIs and search tools are prone to transient timeouts. The framework incorporates **Tenacity-powered automatic retry policies**:
* When a query matches the failure condition (e.g., `__FLAKY_TEST__`), the tool raises a simulated transient network timeout on attempt 1.
* The `@retry` wrapper intercepts the exception, logs the event to `logs/agent_activity.log`, waits for the backoff duration (100ms), and re-executes.
* Attempt 2 succeeds, allowing the agent to recover autonomously without aborting the task or entering a `FAILED` state.

---

## 🗄️ Database & Ephemeral State Architecture

### PostgreSQL `tasks` Table (System of Record)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY, DEFAULT gen_random_uuid()` | Unique workflow session identifier |
| `prompt` | `TEXT` | `NOT NULL` | The initial task prompt |
| `status` | `VARCHAR(50)` | `NOT NULL` | `PENDING`, `RUNNING`, `AWAITING_APPROVAL`, `RESUMED`, `COMPLETED`, `FAILED` |
| `result` | `TEXT` | `NULL` | Final synthesized output |
| `agent_logs` | `JSONB` | `NULL` | Structured audit trail of agent actions and timestamps |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT NOW()` | Task creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT NOW()` | Last update timestamp |

### Redis Multi-Role Architecture
1. **Ephemeral Shared Scratchpad (`task:<task_id>:workspace`)**: Fast in-memory key-value store for passing intermediate draft payloads between agents without generating heavy database transactions.
2. **Pub/Sub Status Streaming (`task:<task_id>:status`)**: Event channel pushing JSON status updates directly to WebSocket consumers.
3. **Celery Broker & Result Backend**: Redis DB 1 & DB 2 manage asynchronous task distribution.

---

## 🛠️ Environment Configuration (`.env.example`)

Create your `.env` configuration:

```env
# LLM Provider Configuration (NVIDIA NIM API)
LLM_API_KEY="nvapi-your-nvidia-api-key"
LLM_BASE_URL="https://integrate.api.nvidia.com/v1"
LLM_MODEL="nvidia/nemotron-3-ultra-550b-a55b"

# PostgreSQL Database
DATABASE_URL="postgresql://user:password@db:5432/agent_db"

# Redis Cache & Message Broker
REDIS_URL="redis://redis:6379/0"
CELERY_BROKER_URL="redis://redis:6379/1"
CELERY_RESULT_BACKEND="redis://redis:6379/2"

# Application Configuration
API_PORT="8000"
```

---

## ⚡ Quickstart with Docker Compose

Launch the complete containerized stack:

```bash
docker-compose up --build
```

### Healthcheck Gating:
All 4 services (`agent_db`, `agent_redis`, `agent_api`, `agent_worker`) include automated health checks:
* **`agent_db`**: `pg_isready -U user -d agent_db`
* **`agent_redis`**: `redis-cli ping`
* **`agent_api`**: `curl -f http://localhost:8000/health`
* **`agent_worker`**: Waits for `db` and `redis` to be healthy before booting Celery.

---

## 📡 REST API & WebSocket Reference

### 1. Healthcheck
* **`GET /health`**
  ```json
  { "status": "ok" }
  ```

### 2. Initiate Agent Task
* **`POST /api/v1/tasks`**
  * **Request Body:**
    ```json
    {
      "prompt": "Research the key features of LangGraph and CrewAI. Write a short comparison summary for a technical audience."
    }
    ```
  * **Response (`202 Accepted`, <500ms):**
    ```json
    {
      "task_id": "123e4567-e89b-12d3-a456-426614174000",
      "status": "PENDING"
    }
    ```

### 3. Retrieve Task Status & Agent Audit Trail
* **`GET /api/v1/tasks/{task_id}`**
  * **Response (`200 OK`):**
    ```json
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "prompt": "Research the key features of LangGraph and CrewAI...",
      "status": "AWAITING_APPROVAL",
      "result": null,
      "agent_logs": [
        {
          "agent": "ResearchAgent",
          "action": "Searching for LangGraph features",
          "timestamp": "2026-08-19T20:00:05Z"
        },
        {
          "agent": "WritingAgent",
          "action": "Drafting comparison summary",
          "timestamp": "2026-08-19T20:01:15Z"
        }
      ],
      "created_at": "2026-08-19T20:00:00Z",
      "updated_at": "2026-08-19T20:01:15Z"
    }
    ```

### 4. Human Approval (Resume Paused Workflow)
* **`POST /api/v1/tasks/{task_id}/approve`**
  * **Request Body:**
    ```json
    {
      "approved": true,
      "feedback": "Looks great! Ready to finalize."
    }
    ```
  * **Response (`200 OK`):**
    ```json
    {
      "task_id": "123e4567-e89b-12d3-a456-426614174000",
      "status": "RESUMED"
    }
    ```

### 5. Real-Time Status Streaming (WebSocket)
* **`ws://localhost:8000/ws/tasks/{task_id}`** (Live WebSocket Stream)
  * **Streamed Payloads:**
    ```json
    { "task_id": "123e4567-e89b-12d3-a456-426614174000", "status": "RUNNING" }
    { "task_id": "123e4567-e89b-12d3-a456-426614174000", "status": "AWAITING_APPROVAL" }
    { "task_id": "123e4567-e89b-12d3-a456-426614174000", "status": "COMPLETED" }
    ```
* **`GET /ws/tasks/{task_id}`** (WebSocket Connection & Handshake Guide)
  * **Response (`200 OK`):**
    ```json
    {
      "status": "available",
      "websocket_url": "ws://localhost:8000/ws/tasks/123e4567-e89b-12d3-a456-426614174000",
      "channel": "task:123e4567-e89b-12d3-a456-426614174000:status",
      "protocol": "ws",
      "message_format": {
        "task_id": "123e4567-e89b-12d3-a456-426614174000",
        "status": "RUNNING"
      }
    }
    ```

---

## 🧪 Automated Testing

Run the comprehensive 13-test pytest suite covering API endpoints, WebSocket routing & schema validation, graph compilation, retry logic, structured logging, and native checkpointer interruption/resumption:

```bash
python -m pytest tests/ -v
```

```text
tests/test_api.py::test_health_check PASSED                              [  7%]
tests/test_api.py::test_create_task PASSED                               [ 15%]
tests/test_api.py::test_get_nonexistent_task PASSED                      [ 23%]
tests/test_api.py::test_get_invalid_uuid_task PASSED                     [ 30%]
tests/test_websocket.py::test_websocket_router_registration PASSED       [ 38%]
tests/test_websocket.py::test_websocket_info_valid_task PASSED           [ 46%]
tests/test_websocket.py::test_websocket_info_invalid_uuid PASSED         [ 53%]
tests/test_websocket.py::test_websocket_info_nonexistent_task PASSED     [ 61%]
tests/test_workflow.py::test_graph_compilation PASSED                    [ 69%]
tests/test_workflow.py::test_flaky_tool_retry PASSED                     [ 76%]
tests/test_workflow.py::test_workspace_key_format PASSED                 [ 84%]
tests/test_workflow.py::test_structured_agent_activity_logger PASSED     [ 92%]
tests/test_workflow.py::test_native_checkpointer_interrupt_and_resume PASSED [100%]

============================== 13 passed in 0.50s ==============================
```

---

## 🔍 Architectural Trade-offs & Production Engineering

This section analyzes key engineering trade-offs and enterprise best practices implemented in this architecture:

### 1. Native LangGraph Checkpointing & Resumption
* **Implementation**: The StateGraph is compiled with `checkpointer = MemorySaver()` and `interrupt_before=["approval"]`. When executed with `thread_id`, the workflow automatically pauses at the approval node.
* **Resilience Pattern**: Upon human approval, `resume_agent_workflow` calls `agent_graph.update_state()` with `as_node="writing"` and resumes natively via `agent_graph.invoke(None, config)`. If executing across isolated multi-container workers where in-memory state is segregated, it seamlessly rehydrates state from PostgreSQL and Redis, guaranteeing 100% cross-process uptime without repeating prior execution steps.
* **Production Scaling**: For multi-pod Kubernetes clusters, swap `MemorySaver()` with `PostgresSaver(conn)` to persist graph checkpoints directly to relational database tables.

### 2. Thread-Safe File Logging with `JsonFormatter`
* **Implementation**: Refactored in `src/agents/logger.py` to use Python’s standard `logging.FileHandler` attached to a named logger with `python-json-logger`'s `JsonFormatter`.
* **Benefits**: Guarantees atomic, buffered writes to `logs/agent_activity.log` without OS-level file contention across concurrent worker threads, while maintaining valid line-delimited NDJSON formatting.

### 3. Asynchronous WebSocket Pub/Sub Streaming
* **Current Pattern**: Polling `pubsub.get_message(timeout=1.0)` inside an `asyncio.sleep(0.1)` loop.
* **Trade-off**: Handles quick connection teardowns gracefully without dangling socket connections.
* **Production Path**: Use `aioredis` async iterator (`async for message in pubsub.listen():`), which awaits incoming messages reactively, eliminating polling latency and minimizing CPU consumption under high concurrency.

### 4. Distributed State Tracking for Fault-Tolerant Retries
* **Current Pattern**: The simulated retry mechanism tracks attempt counts in an in-memory dictionary (`flaky_tool_attempts`).
* **Trade-off**: Lightweight and self-contained for local test environments.
* **Production Path**: In distributed setups where retries execute across distinct Celery worker containers, state must be stored in Redis (`INCR task:<task_id>:flaky_attempts`) with an expiring TTL.

---

## 📁 Repository Structure

```
.
├── docker-compose.yml       # 4-tier orchestration (api, worker, db, redis)
├── Dockerfile               # Production multi-stage container build
├── .env.example             # Documented environment template
├── README.md                # System documentation with native Mermaid diagrams
├── requirements.txt         # Core dependencies
├── pytest.ini               # Test configuration
├── logs/
│   └── agent_activity.log   # Line-delimited JSON audit trail
├── src/
│   ├── main.py              # FastAPI lifespan & app initialization
│   ├── api/                 # REST routes, schemas, and WebSockets
│   ├── worker/              # Celery task definitions & app instance
│   ├── agents/              # LangGraph StateGraph, nodes, tools & workspace
│   ├── db/                  # PostgreSQL engine, sessionmaker & models
│   ├── ui/                  # Single-page interactive Web Dashboard
│   └── config/              # Pydantic BaseSettings & Redis connection
└── tests/                   # Pytest automated test suite (13 tests)
```
