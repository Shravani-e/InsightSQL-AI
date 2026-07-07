# InsightSQL AI Flow and Setup Commands

This guide gets InsightSQL AI from local folder to working analytics app. The fast path uses built-in sample data. The production path connects PostgreSQL.

## Runtime Flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Streamlit UI
    participant Orchestrator
    participant Schema as Schema Agent
    participant Planner as Query Planner
    participant SQL as SQL Agent
    participant Validator as SQL Validator
    participant DB as PostgreSQL or Sample DB
    participant Viz as Visualization Agent
    participant Insight as Insight Agent

    User->>UI: Ask a question
    UI->>Orchestrator: analyze(question)
    Orchestrator->>Schema: Find relevant schema
    Schema-->>Orchestrator: Schema context
    Orchestrator->>Planner: Build query plan
    Planner-->>Orchestrator: Structured JSON plan
    Orchestrator->>SQL: Generate PostgreSQL SQL
    SQL-->>Orchestrator: SQL query
    Orchestrator->>Validator: Validate SQL
    Validator-->>Orchestrator: Validation report
    Orchestrator->>DB: Execute SELECT query
    DB-->>Orchestrator: Result DataFrame
    Orchestrator->>Viz: Build chart
    Orchestrator->>Insight: Generate insight
    Orchestrator-->>UI: Plan, SQL, data, chart, insight
```

## Fast Start: Run With Sample Data

Use this path when you want to see the product work immediately.

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown by Streamlit, usually:

```text
http://localhost:8501
```

Ask:

```text
Which branch had the highest average placement package in 2025?
```

If PostgreSQL is not running, the app will show a warning and use the in-memory sample database.

## Docker PostgreSQL Setup

Start PostgreSQL:

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
docker compose up -d postgres
```

Load Hugging Face placement data:

```powershell
python scripts/load_huggingface_dataset.py --replace --limit 500
```

Run Streamlit:

```powershell
streamlit run app.py
```

## Production Setup: PostgreSQL

Create the database:

```powershell
createdb insightsql
```

If `createdb` is not available, use `psql`:

```sql
CREATE DATABASE insightsql;
```

Load schema and sample data:

```powershell
psql -U postgres -d insightsql -f database/schema.sql
psql -U postgres -d insightsql -f database/sample_data.sql
```

Update `.env`:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql
GEMINI_API_KEY=your_google_gemini_api_key
GEMINI_MODEL=gemini-1.5-flash
SQL_MAX_RETRIES=2
```

Restart Streamlit:

```powershell
streamlit run app.py
```

## Run the FastAPI Backend

Start the API:

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
uvicorn api:app --reload
```

Health check:

```powershell
curl http://127.0.0.1:8000/health
```

Analyze a question:

```powershell
curl -X POST http://127.0.0.1:8000/analyze -H "Content-Type: application/json" -d "{\"question\":\"Which branch had the highest average placement package in 2025?\"}"
```

## Run Tests

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
pytest
```

## Add a Different PostgreSQL Database

Point `DATABASE_URL` to the new database:

```env
DATABASE_URL=postgresql+psycopg2://username:password@localhost:5432/your_database_name
```

Then restart:

```powershell
streamlit run app.py
```

For databases with a different schema, add a Gemini API key. The deterministic fallback SQL is designed for the included placement analytics schema, while Gemini can use the live schema context for new domains.

## Common Issues

### PostgreSQL connection refused

Meaning:

```text
PostgreSQL is not running on localhost:5432.
```

Fix:

```powershell
streamlit run app.py
```

The app will still run with sample data. To use PostgreSQL, start the PostgreSQL service and confirm your `.env` connection string.

### requirements.txt not found

You are in the wrong folder.

Fix:

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
pip install -r requirements.txt
```

### Gemini not generating SQL

The app can still run with fallback SQL for the sample questions. For broader database support, set:

```env
GEMINI_API_KEY=your_google_gemini_api_key
```
