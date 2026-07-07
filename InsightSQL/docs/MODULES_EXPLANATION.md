# Modules Explanation 📦

This document details the classes, functions, inputs, outputs, and dependencies for all modules in the InsightSQL AI project.

---

## 1. Agent Subsystem (`agents/`)

### `orchestrator.py`
*   **Purpose:** Coordinates the sequential execution of the multi-agent pipeline.
*   **Responsibilities:** Loads configurations, sets up active agents, runs the text-to-insight pipeline, logs execution times, and structures payloads for the UI/API.
*   **Classes:**
    *   `PipelineMetrics`: Dataclass to track milliseconds consumed by each agent.
    *   `AnalyticsResponse`: Holds the final `QueryResult`, Pandas DataFrame, and Plotly chart object.
    *   `InsightSQLOrchestrator`: The execution manager.
*   **Key Functions:**
    *   `analyze(question: str) -> AnalyticsResponse`: Runs agents (Schema -> Planner -> SQL -> Validator -> Correction -> DB -> Viz -> Insight -> Recommendation) and compiles timing records.
*   **Dependencies:** `pandas`, `utils.config`, `utils.db`, all pipeline agents.

### `schema_agent.py`
*   **Purpose:** Filters database schemas to tables relevant to the user query.
*   **Responsibilities:** Prevents database schema contamination between different domains (Placement vs. Spotify) by evaluating table name and column metadata.
*   **Classes:**
    *   `SchemaAgent`: The scoring and selection executor.
*   **Key Functions:**
    *   `run(question: str) -> dict[str, TableInfo]`: Evaluates question keywords and column tags. Returns whitelisted metadata matching the query.
    *   `format_schema(schema: dict[str, TableInfo]) -> str`: Static helper to print schemas (e.g. `table(col type, col type)`) for prompts.
*   **Dependencies:** `utils.db`.

### `planner_agent.py`
*   **Purpose:** Formulates a structured analytical execution plan from a question.
*   **Responsibilities:** Generates JSON instructions detailing tables, filters, metrics, groupings, orderings, and limits.
*   **Classes:**
    *   `QueryPlannerAgent`: Coordinates prompt construction and schema grounding.
*   **Key Functions:**
    *   `run(question: str, relevant_tables: list[str], schema_context: str) -> QueryPlan`: Formulates prompts and parses planning JSON output from model.
*   **Dependencies:** `google-genai`, `utils.config`.

### `sql_agent.py`
*   **Purpose:** Translates query plans into raw PostgreSQL statements.
*   **Responsibilities:** Uses LLMs or deterministic fallback SQL rules for Placement/Spotify datasets.
*   **Classes:**
    *   `SQLGenerationAgent`: Generates SELECT queries.
    *   `_DeepSeekModel`: OpenAI-compatible wrapper to connect with OpenCode `north-mini-code-free` using requests.
    *   `_GoogleGenAIModel`: Wrapper for Google GenAI SDK.
*   **Key Functions:**
    *   `run(plan: QueryPlan, schema_context: str) -> str`: Decides on fallback vs. generative execution.
    *   `create_gemini_model(api_key: str, model_name: str) -> GenerativeModel`: Factory function loading Gemini or OpenCode.
*   **Dependencies:** `requests`, `google-genai`, `utils.config`.

### `validator_agent.py`
*   **Purpose:** Inspects SQL code statically before database run.
*   **Responsibilities:** Detects illegal DML operations, missing table/column names, missing join targets, and grouping syntax issues.
*   **Classes:**
    *   `SQLValidationAgent`: Executes AST-like parsing.
*   **Key Functions:**
    *   `run(sql: str) -> ValidationReport`: Runs validation regex blocks and scopes.
    *   `_has_non_aggregated_columns(select_part: str, schema_metadata: dict) -> bool`: Internal helper to check for non-aggregated columns outside aggregation ranges (parenthesis-aware tokenizer).
*   **Dependencies:** `utils.db`.

### `correction_agent.py`
*   **Purpose:** Repairs invalid SQL statements.
*   **Responsibilities:** Re-generates queries using validation errors and taxonomy categories.
*   **Classes:**
    *   `SQLCorrectionAgent`: Coordinates self-healing.
*   **Key Functions:**
    *   `run(sql: str, report: ValidationReport, plan: QueryPlan, schema_context: str) -> str`: Fixes SQL dynamically or triggers a fallback query.
*   **Dependencies:** `sql_agent.py`.

### `visualization_agent.py`
*   **Purpose:** Generates interactive graphs from query output.
*   **Classes:**
    *   `VisualizationAgent`: Plotly figure creator.
*   **Key Functions:**
    *   `run(dataframe: pd.DataFrame, question: str) -> Figure | None`: Evaluates query words and data columns to pick line, bar, or pie.
*   **Dependencies:** `plotly.express`, `pandas`.

### `insight_agent.py`
*   **Purpose:** Summarizes tabular result sets into natural language business insight.
*   **Classes:**
    *   `InsightAgent`: Insight summarizer.
*   **Key Functions:**
    *   `run(dataframe: pd.DataFrame, question: str) -> str`: Converts dataframes to summaries using LLMs.
*   **Dependencies:** `pandas`, `google-genai`.

### `recommendation_agent.py`
*   **Purpose:** Recommends business actions and follow-up prompts from analytical outputs.
*   **Classes:**
    *   `RecommendationAgent`: Action item generator.
*   **Key Functions:**
    *   `run(dataframe: pd.DataFrame, question: str, insight: str, tables_used: list, schema_context: str) -> Recommendation`: Recommends findings, reasons, and next questions in Pydantic shapes.
*   **Dependencies:** `pandas`, `google-genai`.

---

## 2. Utility & Connection Subsystem (`utils/`)

### `db.py`
*   **Purpose:** Connects to PostgreSQL and extracts database schema configurations.
*   **Classes:**
    *   `ColumnInfo`: Holds name, type, and keys status.
    *   `TableInfo`: Holds name, columns list, and active constraints.
    *   `DatabaseClient`: Handles raw SQL run and schema reading via SQLAlchemy.
*   **Key Functions:**
    *   `get_schema_metadata() -> dict[str, TableInfo]`: Uses SQLAlchemy reflection to extract columns.
    *   `execute_query(sql: str) -> pd.DataFrame`: Runs SELECT queries and wraps output into dataframes.
*   **Dependencies:** `sqlalchemy`, `pandas`.

### `sample_db.py`
*   **Purpose:** Backs up database connection using in-memory SQLite when PostgreSQL is offline.
*   **Classes:**
    *   `SampleDatabaseClient`: In-memory SQLite client.
*   **Dependencies:** `sqlite3`, `pandas`, `db.py`.

### `config.py`
*   **Purpose:** Runtime configurations manager.
*   **Classes:**
    *   `Settings`: Class containing dynamic property values that override configurations at runtime.
*   **Dependencies:** `dotenv`, `os`.

---

## 3. Scripts Subsystem (`scripts/`)

### `load_huggingface_dataset.py`
*   **Purpose:** Downloads campus placement data and loads it to database.
*   **Key Functions:**
    *   `load_dataset(engine, limit, replace)`: Connects to Krooz/Campus_Recruitment_CSV, derives columns, and writes tables.

### `load_spotify_dataset.py`
*   **Purpose:** Downloads Spotify track lists with auto-resume support.
*   **Key Functions:**
    *   `load_dataset(engine, limit, replace)`: Queries existing table count and uses it to offset the Hugging Face API viewer request, preventing redundant calls.
