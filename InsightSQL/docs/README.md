# InsightSQL AI 🔍

InsightSQL AI is an enterprise-grade, multi-agent natural language data analytics platform designed for PostgreSQL. By leveraging state-of-the-art LLMs (Gemini / OpenCode North-Mini-Code) alongside a structured agentic reasoning flow, InsightSQL AI translates plain-text business questions into validated SQL, executes them securely, visualizes the outputs, and generates rich analytical summaries.

---

## 1. Problem Statement
Relational databases contain vast amounts of business intelligence, yet querying them typically requires SQL expertise. Existing natural language interfaces (text-to-SQL tools) suffer from several critical shortcomings:
*   **Hallucinations:** Generating queries that reference non-existent tables or columns.
*   **Syntax Errors:** Writing SQL that fails database compilation.
*   **Lack of Context:** Inability to join related tables correctly or group/aggregate data as intended by the user's business question.
*   **Trust Deficit:** Users receive queries and results without knowing the rationale, steps, or verification metrics behind them.

---

## 2. Solution Approach (SQL-of-Thought)
InsightSQL AI addresses these challenges using a **Multi-Agent Pipeline** inspired by the SQL-of-Thought concept. Rather than passing the entire schema and question to a single LLM in a single prompt, the system breaks the analytics process into distinct, specialized agents:
1.  **Schema Selection:** Dynamically narrows down the active tables to those relevant to the question.
2.  **Structured Query Planning:** Generates a logical step-by-step query plan in JSON before writing any SQL.
3.  **SQL Generation:** Translates the plan into PostgreSQL code (using LLMs with deterministic backward-compatible fallbacks).
4.  **SQL Validation:** Performs schema-aware static validation checks on tables, columns, joins, and aggregations.
5.  **Taxonomy-Guided SQL Correction:** If validation fails, a correction loop automatically diagnoses the error category and repairs the query.
6.  **Visualization:** Creates interactive Plotly charts based on data characteristics.
7.  **Insight & Actionable Recommendation:** Translates result DataFrames into clear business summaries and suggests next steps.

---

## 3. Key Features
*   **Dynamic Schema Mapping & Scoping:** Isolates and secures schema visibility at runtime depending on the selected dataset, preventing table cross-contamination.
*   **Self-Healing SQL Execution:** An automatic correction agent parses syntax and validation errors to repair broken queries before they execute.
*   **Interactive Visualizations:** Renders Plotly pie, line, or bar charts depending on data trends and distribution questions.
*   **Double Database Layer:** Connects to a live Docker PostgreSQL database for production execution, with a transparent SQLite in-memory fallback for offline/demo modes.
*   **Dual-Interface API & Web UI:** Includes a comprehensive Streamlit dashboard for humans and a FastAPI REST backend for service integrations.
*   **Performance Metrics Dashboard:** Detailed timeline breakdown showing execution time for each agent to track API and database latencies.

---

## 4. Technology Stack
*   **Languages:** Python (>= 3.9)
*   **Web Frameworks:** Streamlit (Frontend), FastAPI (Backend API), Uvicorn
*   **Database & ORM:** PostgreSQL (Production DB), SQLite (In-Memory Fallback), SQLAlchemy
*   **Data Science:** pandas, Plotly
*   **AI Integration:** google-genai (Gemini SDK), OpenAI-compatible API wrapper for OpenCode (`north-mini-code-free`)
*   **Testing:** pytest
*   **Infrastructure:** Docker, Docker Compose

---

## 5. System Architecture
The following diagram illustrates how the system coordinates the multi-agent pipeline:

```mermaid
flowchart TD
    User([User]) -->|Ask Question| UI[Streamlit UI]
    User -->|API Request| API[FastAPI /analyze]
    UI -->|Orchestrate| Orch[InsightSQL Orchestrator]
    API -->|Orchestrate| Orch
    
    subgraph Multi-Agent Pipeline
        Orch -->|1. Filter Tables| SA[Schema Agent]
        SA -->|2. Generate JSON Plan| PA[Query Planner Agent]
        PA -->|3. Write SQL| SQLA[SQL Generation Agent]
        SQLA -->|4. Parse & Check| VA[SQL Validation Agent]
        VA -->|5. Fix (If Invalid)| CA[SQL Correction Agent]
        CA -->|Re-Validate| VA
    end
    
    VA -->|6. Execute| DB[(PostgreSQL / SQLite)]
    DB -->|Result DataFrame| VIZ[Visualization Agent]
    DB -->|Result DataFrame| IA[Insight Agent]
    IA -->|Extract Summary| RA[Recommendation Agent]
    
    VIZ -->|Render Plots| UI
    IA -->|Render Insight| UI
    RA -->|Show Recommendations| UI
```

---

## 6. Project Directory Structure
```text
InsightSQL/
├── agents/             # Multi-agent implementations (Orchestrator, SQL Gen, Validator, etc.)
├── database/           # SQL schemas (schema.sql, spotify_schema.sql) & sample data
├── docs/               # Detailed documentation markdown files
├── scripts/            # Database creation & Hugging Face dataset loading scripts
├── tests/              # Unit tests for verification
├── utils/              # Configuration loaders and DB client connections
├── .env                # Environmental configuration
├── app.py              # Streamlit dashboard application
├── api.py              # FastAPI REST backend service
├── docker-compose.yml  # Docker postgres service configuration
└── requirements.txt    # Project dependencies catalog
```

---

## 7. Quick Installation & Running Instructions

### Step 1: Clone and Set Up Virtual Environment
```powershell
git clone <repository_url>
cd InsightSQL
python -m venv .venv
# On Windows
.\.venv\Scripts\Activate.ps1
# On macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Initialize Database (Docker Postgres)
Start PostgreSQL in Docker and load initial Hugging Face datasets:
```powershell
docker compose up -d postgres
python scripts/load_huggingface_dataset.py --replace --limit 500
python scripts/load_spotify_dataset.py --replace --limit 1000
```

### Step 3: Run the Streamlit Application
```powershell
streamlit run app.py
```
Open your browser to `http://localhost:8501`.

---

## 8. Screenshot Placeholders
*   *UI Home Page Layout:* Displays the dataset selection drop-down, dynamic sample questions, and primary query input.
*   *Metrics & Pipeline Timings:* Visualization of the relative execution times of each agent.
*   *Interactive Plotly Visualization:* Showing line/bar charts corresponding to data queries.

---

## 9. Contributors & License
*   **Project License:** Apache 2.0 License.
*   **Contributors:** InsightSQL Development Team.
