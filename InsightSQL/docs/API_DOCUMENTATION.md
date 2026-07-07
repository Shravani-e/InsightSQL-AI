# API Documentation 🔌

InsightSQL AI publishes its multi-agent analytics pipeline via a REST API backend developed with FastAPI and hosted on Uvicorn. This enables developer integrations, programmatic reporting, and dashboard connectivity.

---

## 1. Specifications Overview
*   **Host:** `http://127.0.0.1:8000` (Local default)
*   **Interface format:** RESTful JSON
*   **Documentation URL:** `http://127.0.0.1:8000/docs` (Swagger UI)
*   **Alternative Spec:** `http://127.0.0.1:8000/redoc` (ReDoc)

---

## 2. API Endpoints

### Endpoint 1: Health Check
Verify the server status and connection health.

*   **URL Path:** `/health`
*   **HTTP Method:** `GET`
*   **Authentication:** None Required
*   **Query Parameters:** None
*   **Response Body (JSON):**
    ```json
    {
      "status": "ok"
    }
    ```

---

### Endpoint 2: Run Analytics Query
Submit a natural language business question to analyze against the database.

*   **URL Path:** `/analyze`
*   **HTTP Method:** `POST`
*   **Authentication:** None Required
*   **Headers:**
    *   `Content-Type: application/json`
*   **Request Body Schema (Pydantic):**
    *   `question` (string, required): The natural language analytics query (minimum 3 characters).
*   **Request Body Example:**
    ```json
    {
      "question": "Which branch had the highest average placement package in 2025?"
    }
    ```

*   **Response Body Example (Success - 200 OK):**
    ```json
    {
      "question": "Which branch had the highest average placement package in 2025?",
      "plan": {
        "steps": [
          "Join students, placements, and companies tables.",
          "Filter where placements.year is 2025.",
          "Group by students.branch.",
          "Calculate AVG(companies.package) sorted descending."
        ],
        "tables": ["students", "placements", "companies"],
        "filters": ["placements.year = 2025"],
        "metrics": ["students.branch", "ROUND(AVG(companies.package), 2) AS average_package"],
        "group_by": ["students.branch"],
        "order_by": ["average_package DESC"],
        "limit": 1
      },
      "sql": "SELECT students.branch, ROUND(AVG(companies.package), 2) AS average_package FROM students JOIN placements ON students.student_id = placements.student_id JOIN companies ON placements.company_id = companies.company_id WHERE placements.year = 2025 GROUP BY students.branch ORDER BY average_package DESC LIMIT 1",
      "validation": {
        "valid": true,
        "errors": [],
        "categories": []
      },
      "rows": [
        {
          "branch": "CSE",
          "average_package": 37.33
        }
      ],
      "insight": "CSE leads with 37.33 for average package and outperforms ECE by 78.7%.",
      "recommendation": {
        "finding": "CSE placements achieved the highest average package at 37.33L in 2025.",
        "reasons": [
          "High industry demand for CSE students.",
          "Strong programming curriculum and project focus."
        ],
        "actions": [
          "Maintain curriculum alignment with technology trends.",
          "Expand company partnerships for other branches."
        ],
        "follow_ups": [
          "What companies hired CSE students?",
          "Average package for other branches in 2025?"
        ]
      }
    }
    ```

---

## 3. Error Codes & Payloads

### Error 1: Request Validation Error (422 Unprocessable Entity)
Returned when the request body schema is incorrect (e.g. missing `question` property or short strings).
```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "question"],
      "msg": "String should have at least 3 characters",
      "input": "ab"
    }
  ]
}
```

### Error 2: Internal Pipeline Server Error (500 Internal Server Error)
Returned when database connections fail, or validation errors cannot be fixed by the correction loop.
```json
{
  "detail": "Generated SQL failed validation: ['Query uses aggregation with non-aggregated columns but has no GROUP BY clause.']"
}
```
