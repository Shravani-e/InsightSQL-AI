# System Workflow 🔄

This document details the step-by-step lifecycle of a natural language analytics query as it passes through the InsightSQL AI processing components.

---

## 1. Complete Workflow Diagram

```mermaid
flowchart TD
    User([User]) -->|1. Select Dataset & Ask Question| UI[Streamlit UI]
    UI -->|2. Scope Tables| Scope[Scope Filter]
    Scope -->|3. Filtered Metadata| Orch[InsightSQL Orchestrator]
    
    subgraph Analysis Phase
        Orch -->|4. Parse Key/Column hits| SA[Schema Agent]
        SA -->|Relevant Schema Context| PA[Query Planner Agent]
        PA -->|5. Generate JSON Plan| SQLA[SQL Gen Agent]
        SQLA -->|6. Generate SELECT query| VA[SQL Validator Agent]
    end
    
    subgraph Correction Loop
        VA -->|7. Check AST & Rules| Check{Is SQL Valid?}
        Check -->|No| CA[SQL Correction Agent]
        CA -->|8. Fix SQL based on category| VA
    end
    
    subgraph Data Operations
        Check -->|Yes| DB[(PostgreSQL / SQLite)]
        DB -->|9. Result DataFrame| VIZ[Visualization Agent]
        DB -->|9. Result DataFrame| IA[Insight Agent]
        IA -->|10. Text Summary| RA[Recommendation Agent]
    end
    
    VIZ -->|Plotly Figure| Final[Final Dashboard Payload]
    IA -->|Insight| Final
    RA -->|Actions & Metrics| Final
    Final -->|Render Tabs| User
```

---

## 2. Step-by-Step Execution Lifecycle

### Step 1: User Interaction & Scoping
*   **Action:** The user opens the Streamlit interface, selects an analytics domain (e.g. `"🎵 Spotify Music Analytics"`), and inputs a question (e.g. *"what are the top 5 explicit songs by popularity?"*).
*   **Scoping:** The UI retrieves the active table whitelist associated with the selected domain:
    ```python
    DATASET_TABLES = {
        "🎵 Spotify Music Analytics": {"artists", "genres", "tracks"},
        "🎓 Placement Analytics": {"students", "companies", "placements", "raw_hf_placement_records"},
    }
    ```
    Only the metadata for these tables is forwarded to the orchestrator.

### Step 2: Schema Processing
*   **Action:** The `SchemaAgent` scores each active table based on word associations between the query tokens and table names/column attributes.
*   **Result:** It isolates the relevant subsets (e.g. `tracks` and `artists`) and formats them as a schema definition string:
    `tracks(track_id VARCHAR, track_name VARCHAR, popularity INTEGER, explicit BOOLEAN)`

### Step 3: Query Planning (AI Execution)
*   **Action:** The `QueryPlannerAgent` formats a planning prompt and calls the configured LLM (Gemini or OpenCode North-Mini-Code).
*   **Output:** The model outputs a validated JSON plan:
    ```json
    {
      "tables": ["tracks"],
      "filters": ["tracks.explicit = TRUE"],
      "metrics": ["tracks.track_name", "tracks.popularity"],
      "group_by": [],
      "order_by": ["tracks.popularity DESC"],
      "limit": 5
    }
    ```

### Step 4: SQL Generation (AI / Fallback Execution)
*   **Action:** The `SQLGenerationAgent` receives the plan. It first checks if the question matches a deterministic template. If not, it requests the LLM to write the query based on the plan.
*   **Output:** Generates raw SELECT SQL:
    `SELECT track_name, popularity FROM tracks WHERE explicit = TRUE ORDER BY popularity DESC LIMIT 5`

### Step 5: SQL Static Validation (Safety Verification)
*   **Action:** The `SQLValidationAgent` runs static validation checks:
    1.  Verifies the SQL starts with `SELECT` (read-only enforcement).
    2.  Confirms tables and columns exist in the active schema whitelist.
    3.  Checks join clauses against known relationships.
    4.  Ensures proper grouping columns are present if aggregations exist alongside plain columns.
*   **Result:** Outputs a `ValidationReport` containing list of errors and taxonomies.

### Step 6: Taxonomy-Guided Correction (Self-Healing Loop)
*   **Action:** If `ValidationReport.valid` is `False`, the orchestrator invokes the `SQLCorrectionAgent`.
*   **Execution:** The correction agent feeds the broken SQL and validation errors to the LLM to patch the syntax. It then runs validation again. If validation fails twice, the orchestrator raises a `ValueError` to block invalid database queries.

### Step 7: Database Operations
*   **Action:** The validated query is run on PostgreSQL (using SQLAlchemy) or the SQLite memory fallback.
*   **Output:** Returns a Pandas DataFrame containing the result rows.

### Step 8: Visual & Narrative Generation
*   **Action:** 
    *   `VisualizationAgent` parses the columns of the DataFrame. Since time or percent keywords are absent, it renders a Plotly **bar chart** plotting `popularity` against `track_name`.
    *   `InsightAgent` summarizes the tabular results.
    *   `RecommendationAgent` produces next-step prompts and logical reasons for the trends.
*   **Output:** Renders tabs on the Streamlit dashboard containing the visual charts, data tables, performance timelines, and SQL codes.

---

## 3. Error Handling Flow
The pipeline has multiple layers of defense:
*   **Schema Filtration:** Blocks access to tables of inactive domains at the entrypoint.
*   **Read-Only Validation:** Rejects any SQL statement not starting with `SELECT`.
*   **Fallback database:** Fallback SQLite database prevents app crashes if PostgreSQL is offline.
*   **LLM Rate-Limit Backoff:** Auto-retries with incremental wait periods when API limits are hit.
