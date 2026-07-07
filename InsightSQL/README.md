# InsightSQL AI

InsightSQL AI is a production-oriented natural-language analytics platform for PostgreSQL. A user asks a business question, the system inspects schema metadata, creates a query plan, generates SQL, validates and corrects it, executes it, visualizes the result, and summarizes the analytical insight.

Target question:

```text
Which branch had the highest average placement package in 2025?
```

Expected workflow:

1. Identify `students`, `placements`, and `companies`.
2. Join placements to students and companies.
3. Filter `placements.year = 2025`.
4. Group by branch.
5. Calculate average package.
6. Sort descending and return the top branch.
7. Render a bar chart and summary insight.

## Architecture

- `SchemaAgent`: reads and filters schema metadata.
- `QueryPlannerAgent`: turns a question into structured reasoning JSON.
- `SQLGenerationAgent`: uses Gemini when configured, with deterministic fallbacks for supported analytics questions.
- `SQLValidationAgent`: checks table names, columns, joins, aggregation shape, and read-only SQL.
- `SQLCorrectionAgent`: repairs SQL using taxonomy-guided fallback correction.
- `VisualizationAgent`: creates Plotly bar, line, or pie charts based on the data shape.
- `InsightAgent`: generates concise business insight text from the result DataFrame.
- `RecommendationAgent`: analyzes the insight and data to propose actionable next steps, reasons, and follow-up questions.

## Technologies & Libraries Used

### Core Frameworks
- **Streamlit**: Interactive web frontend UI.
- **FastAPI & Uvicorn**: High-performance REST API backend.

### Database & Data Handling
- **PostgreSQL**: Primary relational database.
- **SQLite**: In-memory fallback mock database for testing without Postgres.
- **SQLAlchemy**: Schema introspection, connection pooling, and query execution.
- **psycopg2**: PostgreSQL database driver.
- **pandas**: Data manipulation, DataFrame execution, and passing data to visuals.

### AI & Agents
- **Gemini (google-genai)**: Large Language Model for query planning, SQL generation, insight extraction, and recommendations. Includes retry-with-backoff logic for API rate limits.

### Visualization & Utilities
- **Plotly**: Generation of interactive bar, line, and pie charts.
- **pytest**: Comprehensive unit testing framework for agents.
- **python-dotenv**: Environment variable management.
- **Hugging Face Datasets API**: For loading external datasets into PostgreSQL.
- **Docker**: Containerization for the PostgreSQL database.

## Project Structure

```text
InsightSQL/
  app.py
  api.py
  agents/
  database/
  tests/
  utils/
  .env
  .env.example
  README.md
  requirements.txt
```

## Setup

Create and activate a virtual environment:

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Docker PostgreSQL Setup

Start PostgreSQL in Docker:

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
docker compose up -d postgres
```

The container creates the `insightsql` database and loads:

- `database/schema.sql`
- `database/sample_data.sql`

Check the database is healthy:

```powershell
docker compose ps
```

Load the datasets using the provided loader scripts:

```powershell
python scripts/load_huggingface_dataset.py --replace --limit 500
python scripts/load_spotify_dataset.py --replace --limit 1000
```

Default Hugging Face source:

```text
Krooz/Campus_Recruitment_CSV
```

This public dataset has CGPA, internships, projects, aptitude score, marks, training, and placement status. It does not include company, branch, or package, so the loader stores the original rows in `raw_hf_placement_records` and derives normalized `students`, `companies`, and `placements` rows for analytics.

Stop Docker PostgreSQL:

```powershell
docker compose down
```

Reset the database volume:

```powershell
docker compose down -v
docker compose up -d postgres
```

## Manual PostgreSQL Setup

Create a PostgreSQL database using whatever tool you prefer (e.g. pgAdmin) or using the provided Python helper:

```powershell
python scripts/create_db.py
```

Apply schema and load datasets:

```powershell
python scripts/init_schema.py
python scripts/load_huggingface_dataset.py
python scripts/load_spotify_dataset.py
```

Update `.env` if your PostgreSQL credentials differ:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-1.5-flash
```

Gemini is optional for local demos. Without `GEMINI_API_KEY`, the SQL agent uses deterministic fallback SQL for the sample query set.

## Run Streamlit

```powershell
streamlit run app.py
```

## Run FastAPI

```powershell
uvicorn api:app --reload
```

Then call:

```http
POST http://127.0.0.1:8000/analyze
Content-Type: application/json

{"question": "Which branch had the highest average placement package in 2025?"}
```

## Run Tests

```powershell
pytest
```

The unit tests validate planning, SQL generation, SQL validation, correction, visualization selection, and insight generation without requiring a live PostgreSQL database.

## Example SQL

```sql
SELECT students.branch, ROUND(AVG(companies.package), 2) AS average_package
FROM students
JOIN placements ON students.student_id = placements.student_id
JOIN companies ON placements.company_id = companies.company_id
WHERE placements.year = 2025
GROUP BY students.branch
ORDER BY average_package DESC
LIMIT 1;
```

With the included sample data, CSE is the top branch for average package in 2025.
