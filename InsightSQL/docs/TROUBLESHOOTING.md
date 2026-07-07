# Troubleshooting Guide 🛠️

This document describes how to troubleshoot common runtime, database, API, and UI configuration errors within the InsightSQL AI platform.

---

## 1. Quick Debugging Checklist
Before analyzing specific errors, verify the following:
*   [ ] Active Python virtual environment is loaded (`source .venv/bin/activate` or `.\.venv\Scripts\Activate.ps1`).
*   [ ] Python version is `3.9` or higher.
*   [ ] The `.env` file exists in the root directory and contains keys for the active provider (`LLM_PROVIDER=deepseek` requires `DEEPSEEK_API_KEY`, etc.).
*   [ ] If using PostgreSQL, confirm the Docker container is running (`docker compose ps`).

---

## 2. Common Issues & Solutions

### Issue 1: `ValueError: Generated SQL failed validation: [...]`
*   **Symptom:** The query fails before database run with a validation error list.
*   **Cause:**
    1.  The LLM generated a query referencing a table or column that does not exist in the whitelisted schema.
    2.  An aggregation query lacks a `GROUP BY` clause.
    3.  A join was written incorrectly.
*   **Solution:**
    *   If using standard placement/spotify questions, ensure database migrations have run using:
        ```bash
        python scripts/load_huggingface_dataset.py --replace --limit 500
        ```
    *   Check that the LLM is configured correctly. A poor base model might fail the correction agent loop. Ensure `DEEPSEEK_MODEL` is set to a code-optimized model like `north-mini-code-free`.

---

### Issue 2: `ClientError: 429 RESOURCE_EXHAUSTED` or `Rate Limit Exceeded`
*   **Symptom:** Long pauses followed by connection tracebacks pointing to GenAI SDK calls.
*   **Cause:**
    1.  Exceeded daily or per-minute request quotas on the free LLM API tier.
    2.  Fast consecutive clicks on the Streamlit dashboard triggering multiple parallel pipeline runs.
*   **Solution:**
    *   Check your `.env` settings to verify you are using the intended provider (`LLM_PROVIDER`).
    *   If using Gemini, configure paid billing details at `console.join.google.dev` or configure a longer wait delay.
    *   If using OpenCode, verify API key status on their portal.

---

### Issue 3: Streamlit warning "PostgreSQL is not reachable... using sample data"
*   **Symptom:** Streamlit UI displays a yellow warning box under the input form, and placement analytics results are limited to a small static mock set.
*   **Cause:**
    1.  The PostgreSQL Docker container is stopped.
    2.  The `DATABASE_URL` parameter in `.env` is incorrect or pointing to the wrong port.
*   **Solution:**
    *   Start Postgres by executing:
        ```bash
        docker compose up -d postgres
        ```
    *   Verify connectivity:
        ```bash
        docker compose ps
        ```
    *   Check if port `5432` is occupied by a native PostgreSQL installation. If so, modify the port binding inside `docker-compose.yml` (e.g. mapping `"5433:5432"`) and update the `DATABASE_URL` env.

---

### Issue 4: `ModuleNotFoundError` during startup
*   **Symptom:** Script terminates immediately with missing package dependencies warnings.
*   **Cause:**
    1.  Missing package installation inside virtual environment.
    2.  Executing python from global system binary rather than virtual environment runner.
*   **Solution:**
    *   Ensure the virtual environment is activated before running requirements:
        ```bash
        pip install -r requirements.txt
        ```

---

## 3. Logs to Inspect
1.  **Docker Database Logs:**
    ```bash
    docker compose logs -f postgres
    ```
2.  **Streamlit Server Output:**
    All traceback errors and print execution times of agents are written to the terminal where `streamlit run app.py` was executed.
3.  **FastAPI Logs:**
    Check standard outputs of the running `uvicorn api:app` process.
