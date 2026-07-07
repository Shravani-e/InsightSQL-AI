# System Architecture 🏛️

## 1. High-Level System Architecture
InsightSQL AI is architected as an agent-based natural language database query pipeline. It decouples interface logic, processing state, database connectivity, and generative model interactions. 

The application provides a Streamlit frontend and a FastAPI backend, both communicating with the central `InsightSQLOrchestrator` to execute queries across PostgreSQL or a fallback SQLite database.

```mermaid
flowchart TD
    subgraph Client Layer
        UI[Streamlit UI]
        API[FastAPI Service]
    end

    subgraph Service Layer
        Orch[InsightSQL Orchestrator]
    end

    subgraph Multi-Agent Pipeline
        SA[Schema Agent]
        PA[Query Planner Agent]
        SQLA[SQL Generation Agent]
        VA[SQL Validation Agent]
        CA[SQL Correction Agent]
        VIZ[Visualization Agent]
        IA[Insight Agent]
        RA[Recommendation Agent]
    end

    subgraph Database Layer
        PG[(PostgreSQL Database)]
        SQLite[(SQLite In-Memory Fallback)]
    end

    UI -->|python call| Orch
    API -->|python call| Orch
    
    Orch --> SA
    Orch --> PA
    Orch --> SQLA
    Orch --> VA
    Orch --> CA
    Orch --> VIZ
    Orch --> IA
    Orch --> RA
    
    VA -->|run query| PG
    VA -->|run query| SQLite
```

---

## 2. Component Diagram
Each agent is structured as an independent module inside the `agents/` folder. This keeps the execution path decoupled and enables independent debugging.

```mermaid
classDiagram
    class InsightSQLOrchestrator {
        +DatabaseClient db_client
        +SchemaAgent schema_agent
        +QueryPlannerAgent planner_agent
        +SQLGenerationAgent sql_agent
        +SQLValidationAgent validator_agent
        +SQLCorrectionAgent correction_agent
        +VisualizationAgent visualization_agent
        +InsightAgent insight_agent
        +RecommendationAgent recommendation_agent
        +analyze(question) AnalyticsResponse
    }
    class SchemaAgent {
        +schema_metadata dict
        +run(question) dict
    }
    class QueryPlannerAgent {
        +GenerativeModel model
        +run(question, relevant_tables, schema_context) QueryPlan
    }
    class SQLGenerationAgent {
        +GenerativeModel model
        +run(plan, schema_context) str
    }
    class SQLValidationAgent {
        +schema_metadata dict
        +run(sql) ValidationReport
    }
    class SQLCorrectionAgent {
        +SQLGenerationAgent sql_agent
        +GenerativeModel model
        +run(sql, report, plan, schema_context) str
    }
    class VisualizationAgent {
        +run(dataframe, question) Figure
    }
    class InsightAgent {
        +GenerativeModel model
        +run(dataframe, question) str
    }
    class RecommendationAgent {
        +GenerativeModel model
        +run(dataframe, question, insight, tables_used, schema_context) Recommendation
    }

    InsightSQLOrchestrator --> SchemaAgent
    InsightSQLOrchestrator --> QueryPlannerAgent
    InsightSQLOrchestrator --> SQLGenerationAgent
    InsightSQLOrchestrator --> SQLValidationAgent
    InsightSQLOrchestrator --> SQLCorrectionAgent
    InsightSQLOrchestrator --> VisualizationAgent
    InsightSQLOrchestrator --> InsightAgent
    InsightSQLOrchestrator --> RecommendationAgent
```

---

## 3. Data Flow Diagram
The data undergoes multiple transformations before returning to the UI:
1.  **Text Input:** User writes a query (e.g. *"size of tracks"*).
2.  **Metadata Scoping:** `app.py` maps the dataset selection and filters available tables.
3.  **Active Schema Context:** Table schemas are formatted as strings.
4.  **Logical Plan (JSON):** Planner produces a structured list of metrics, tables, filters, and limits.
5.  **SQL Statement (String):** Generator outputs raw SQL.
6.  **Validation & Correction Loop:** Checks and fixes syntax, aliases, and grouping columns.
7.  **Execution (Pandas DataFrame):** SQL runs against the database.
8.  **Output Visual & Insights:** Creates Plotly charts and markdown reports.

```mermaid
flowchart LR
    Question([Question]) --> SA[Schema Agent]
    SA -->|Table Metadata| PA[Planner Agent]
    PA -->|JSON Plan| SQLA[SQL Gen Agent]
    SQLA -->|Raw SQL| VA[Validation Agent]
    VA -->|Validation Report| CA[Correction Agent]
    CA -->|Corrected SQL| DB[(PostgreSQL)]
    DB -->|pandas DataFrame| VIZ[Visualization Agent]
    DB -->|pandas DataFrame| IA[Insight Agent]
    IA -->|Insight Summary| RA[Recommendation Agent]
    RA -->|Final Analysis| User([User UI])
```

---

## 4. Sequence Diagram
This diagram shows the runtime sequence of executions for a single query:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant App as app.py
    participant Orch as Orchestrator
    participant SA as Schema Agent
    participant PA as Planner Agent
    participant SQLA as SQL Gen Agent
    participant VA as Validation Agent
    participant CA as Correction Agent
    participant DB as PostgreSQL
    participant IA as Insight Agent

    User->>App: Submits question
    App->>Orch: analyze(question)
    Orchestrator->>SA: Filter schema (question)
    SA-->>Orch: schema_context
    Orch->>PA: Planning(question, schema_context)
    PA-->>Orch: query_plan (JSON)
    Orch->>SQLA: GenerateSQL(query_plan, schema_context)
    SQLA-->>Orch: generated_sql
    Orch->>VA: ValidateSQL(generated_sql)
    VA-->>Orch: validation_report (valid=False)
    Note over Orch, CA: Correction loop runs if invalid
    Orch->>CA: CorrectSQL(generated_sql, report, plan, schema)
    CA-->>Orch: corrected_sql
    Orch->>VA: ValidateSQL(corrected_sql)
    VA-->>Orch: validation_report (valid=True)
    Orch->>DB: execute(corrected_sql)
    DB-->>Orch: dataframe
    Orch->>IA: GenerateInsight(dataframe, question)
    IA-->>Orch: insight_text
    Orch-->>App: UI payload (SQL, Data, Chart, Insights)
    App-->>User: Renders dashboard
```

---

## 5. Architectural Subsystems

### Frontend Subsystem (`app.py`)
Developed using Streamlit, this subsystem provides interactive dataset scoping, question selectboxes, and a multi-tab analytics review board. State tracking is handled through `st.session_state` to sync dataset options.

### Backend Subsystem (`api.py`)
Built with FastAPI, it publishes the analytics pipeline as an API. Using Pydantic models for request validation, Uvicorn hosts the server to accept connections from downstream services.

### Database Subsystem (`utils/db.py`, `utils/sample_db.py`)
Uses SQLAlchemy to inspect databases and compile schema metadata. When the primary PostgreSQL connection fails, it initializes an in-memory SQLite copy loaded with sample placement and music data.

### AI / Model Subsystem (`agents/sql_agent.py`)
Features two model adapters matching a unified `GenerativeModel` interface:
*   `_GoogleGenAIModel`: Wrapper for Google GenAI SDK (includes automatic back-off on rate limits).
*   `_DeepSeekModel`: Wrapper for OpenCode OpenAI-compatible API to call `north-mini-code-free` model over requests.
