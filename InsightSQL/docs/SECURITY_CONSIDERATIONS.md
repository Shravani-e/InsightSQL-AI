# Security Considerations 🔒

This document outlines the security architecture, data protection measures, and secure coding practices implemented to protect the InsightSQL AI platform.

---

## 1. SQL Injection Protection
Because the system converts natural language questions directly into SQL queries that run against PostgreSQL, preventing SQL injection is the highest priority.

### Read-Only Enforcement
1.  **Select-Only Validation:** Every generated SQL string must pass the static check in `SQLValidationAgent`. If a query contains update syntax or lacks a leading `select` keyword, it is rejected immediately:
    ```python
    if not lowered.strip().startswith("select"):
        errors.append("Only SELECT statements are allowed.")
    ```
2.  **Execution Check:** The `DatabaseClient` has duplicate checks in `execute_query` to block any writing transactions:
    ```python
    def execute_query(self, sql: str, parameters: Mapping[str, Any] | None = None) -> pd.DataFrame:
        if not sql.strip().lower().startswith("select"):
            raise ValueError("Only SELECT statements are allowed.")
    ```
3.  **Database-Level Permissions (Best Practice):** In production deployments, configure the database connection user (`DATABASE_URL`) to only have `SELECT` privileges on the target schema. This prevents execution of write operations even if a malicious payload bypasses the application validators.

---

## 2. Dynamic Input Validation
To ensure SQL stability:
*   **Whitelisting:** The schema agent acts as a metadata filter. It maps tables and columns dynamically. Any query planning request referencing non-existent objects is identified as an error by the `SQLValidationAgent` static checks.
*   **API Schema validation:** The FastAPI endpoint parses payloads through strict Pydantic rules (e.g. minimum string lengths, input sanitization) to block malformed parameters.

---

## 3. API & Secret Management
*   **Zero-Storage of Keys:** InsightSQL AI does not write, log, or persist user API keys in a database. All connections to GenAI servers use environment configuration parameters loaded at runtime.
*   **Configuration Exclusion:** The local `.env` configuration file is added to `.gitignore` to prevent accidental commits to public repositories.
*   **Runtime Reload Safety:** The config class reloads variables dynamically, ensuring secrets can be updated without restarting docker services or application runtimes.

---

## 4. Database Security & Docker Isolation
*   **Docker composition isolation:** The PostgreSQL container listens exclusively on port `5432`. In cloud setups, block public mapping of database ports and only allow traffic coming from application subnet addresses (using Security Groups).
*   **Credential Rotation:** Change default credentials (`postgres/postgres`) in the `.env` and `docker-compose.yml` files before publishing staging or production containers.
*   **Local SQL fallbacks:** The SQLite client operates exclusively in-memory (`:memory:`), isolating demo runs from host disk modifications.
