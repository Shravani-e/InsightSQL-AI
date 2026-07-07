# Setup and Configuration ⚙️

This document details the configuration subsystem of InsightSQL AI, explaining environmental variables, dynamic settings loading, secret keys, API parameters, and deployment environments.

---

## 1. Dynamic Config Subsystem (`utils/config.py`)
To prevent environment variables from getting cached inside long-running servers (like Streamlit or FastAPI), the project uses dynamic getters for config variables. Whenever a property (like `settings.llm_provider`) is accessed, the singleton automatically calls `load_dotenv(override=True)` to reload files on disk.

```python
class Settings:
    """Runtime settings for database and LLM access."""

    @property
    def database_url(self) -> str:
        load_dotenv(override=True)
        return os.getenv("DATABASE_URL", "postgresql+psycopg2://...")
```

---

## 2. Environment Variables Catalog

| Variable | Description | Default / Example Value | Required? |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | Database connection string using SQLAlchemy format | `postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql` | Yes |
| `LLM_PROVIDER` | Swaps target LLM client adapter (`gemini` or `deepseek`) | `deepseek` | Yes |
| `GEMINI_API_KEY` | Authentication key for Google Gemini SDK | `AIzaSy...` | Required if `LLM_PROVIDER=gemini` |
| `GEMINI_MODEL` | Google GenAI model variant | `gemini-2.5-flash` | No |
| `DEEPSEEK_API_KEY`| Authentication key for OpenCode completions | `sk-sTbk...` | Required if `LLM_PROVIDER=deepseek` |
| `DEEPSEEK_API_URL`| Endpoint endpoint URL for OpenAI-compatible client | `https://opencode.ai/zen/v1/chat/completions` | No |
| `DEEPSEEK_MODEL`  | Selected OpenCode completion model | `north-mini-code-free` | No |
| `SQL_MAX_RETRIES` | Max attempts the SQLCorrectionAgent has to repair queries | `2` | No |

---

## 3. Database Configurations
*   **Production Engine Connection:** `DATABASE_URL` matches the structure:
    `dialect+driver://username:password@host:port/database`
    *   `postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql` (for PostgreSQL)
*   **SQLite Fallback Execution:** If the orchestrator is unable to establish connection on `DATABASE_URL`, it automatically redirects queries to an in-memory SQLite connection (`sqlite:///:memory:`).

---

## 4. Secret & API Keys Security
*   **Gemini API Key:** Handled through the `google-genai` SDK or `google.generativeai` fallback.
*   **OpenCode API Key:** Passed in HTTP Request Headers under authorization: `Bearer <DEEPSEEK_API_KEY>`.
*   **Best Practices:**
    *   Never commit the `.env` file to version control. It is explicitly added to `.gitignore`.
    *   In hosting environments, inject keys as production environment variables rather than committing files.

---

## 5. Sample `.env` Template
Create a file named `.env` in the root folder with the following format:

```env
# Database Credentials
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql

# Active AI Service ("gemini" or "deepseek")
LLM_PROVIDER=deepseek

# Google Gemini Configuration
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash

# OpenCode / DeepSeek OpenAI-compatible Configurations
DEEPSEEK_API_KEY=sk-sTbkOECsSxEkxaRPHLrpD0XT0OO5Cv37llsTS4Dt7tGZodLWA7cjYNnO4Bi29azi
DEEPSEEK_API_URL=https://opencode.ai/zen/v1/chat/completions
DEEPSEEK_MODEL=north-mini-code-free

# Query Pipeline Settings
SQL_MAX_RETRIES=2
```
