# Folder Structure 📁

This document describes the project directory layout, explaining the purpose of each directory and configuration file, alongside their dependency relationships.

---

## 1. Directory Tree Layout
```text
InsightSQL/
├── agents/                     # Multi-Agent subsystem modules
│   ├── __init__.py             # Exports package modules
│   ├── correction_agent.py     # SQL syntax and semantic correction agent
│   ├── insight_agent.py        # Tabular data business insight summarizer
│   ├── models.py               # Shared Pydantic data schemas and plans
│   ├── orchestrator.py         # End-to-end pipeline execution orchestrator
│   ├── planner_agent.py        # Logical query planning generator
│   ├── recommendation_agent.py # Action items generator
│   ├── schema_agent.py         # Table keyword and schema metadata filter
│   ├── sql_agent.py            # SQL builder and API adapter layer
│   ├── validator_agent.py      # Schema-aware SQL rules verifier
│   └── visualization_agent.py  # Plotly chart configuration mapper
├── database/                   # Initial DB schemas and mock data script inserts
│   ├── __init__.py
│   ├── sample_data.sql         # Raw sample SQL insertions (Students, Companies)
│   ├── schema.sql              # Core placements relational schema
│   └── spotify_schema.sql      # Core Spotify music analytics relational schema
├── docs/                       # Comprehensive project documentation
│   └── (All generated markdown guides)
├── scripts/                    # Scripts for pipeline loading and diagnostics
│   ├── create_db.py            # Local postgres database creator helper
│   ├── init_schema.py          # Relational tables schema initialization script
│   ├── load_huggingface_dataset.py # HF recruiter data download/loader pipeline
│   └── load_spotify_dataset.py # HF Spotify dataset loader (resumable)
├── tests/                      # Validation test suites
│   ├── conftest.py             # Shared pytest fixtures
│   └── test_agents.py          # Unit tests verifying planner, generator, validator, correction
├── utils/                      # Database connectivity client and configs
│   ├── __init__.py
│   ├── config.py               # Reloading env loader settings class
│   ├── db.py                   # Production SQLAlchemy connection client
│   └── sample_db.py            # In-memory SQLite demo client connection
├── .env                        # Configuration file holding API keys and paths (gitignore)
├── .env.example                # Configuration boilerplate template
├── .gitignore                  # Pattern rules to exclude build/local configs
├── api.py                      # FastAPI microservice REST backend service
├── app.py                      # Streamlit interactive human UI dashboard
├── docker-compose.yml          # Container configuration for postgres service
└── requirements.txt            # Catalog listing versioned python dependencies
```

---

## 2. Dependency Relationships

### Subsystem Interdependencies
1.  **UI & API Entrypoints (`app.py`, `api.py`)**
    *   *Depends directly on:* `agents.orchestrator` (to run queries), `utils.db` (for database reflection), `utils.sample_db` (for demo fallbacks), `utils.config` (for settings).
2.  **Orchestrator Subsystem (`agents/orchestrator.py`)**
    *   *Depends directly on:* All specialized agents inside `agents/` (`SchemaAgent`, `QueryPlannerAgent`, `SQLGenerationAgent`, `SQLValidationAgent`, `SQLCorrectionAgent`, `VisualizationAgent`, `InsightAgent`, `RecommendationAgent`) and `utils.config` / `utils.db`.
3.  **Model Adapter Subsystem (`agents/sql_agent.py`)**
    *   *Depends on:* `utils.config` to dynamically read provider type (`LLM_PROVIDER`) and check API keys (`DEEPSEEK_API_KEY` / `GEMINI_API_KEY`).
4.  **Database Connection Subsystem (`utils/db.py`, `utils/sample_db.py`)**
    *   *Depends on:* `utils.config` to read database address strings (`DATABASE_URL`).
5.  **Script Loaders (`scripts/`)**
    *   *Depends on:* `utils.config` to load credentials, and schemas in `database/` to execute tables migrations.
