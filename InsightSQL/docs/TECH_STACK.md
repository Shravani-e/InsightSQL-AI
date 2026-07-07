# Technology Stack 🛠️

This document documents every major technology, framework, database, and library used within the InsightSQL AI project, including the selection rationale, benefits, and alternatives considered.

---

## 1. Programming Languages

### Python (>= 3.9)
*   **Purpose:** Core programming language for all agent logic, data pipelines, backend APIs, and frontend interfaces.
*   **Why Selected:** Industry standard for AI/ML development, data science, and backend APIs. Python provides rich ecosystems for database connections and generative models.
*   **Benefits:** Rapid prototyping, comprehensive library support (SQLAlchemy, Pandas, Plotly), and strong ecosystem integration.
*   **Alternatives:** Go, Node.js, Java. (None offer the equivalent data science and AI integration ecosystem).

---

## 2. Web Frameworks & Servers

### Streamlit
*   **Purpose:** Interactive web dashboard for human interactions.
*   **Why Selected:** Enables building data applications in pure Python without writing HTML/CSS/JavaScript.
*   **Benefits:** Built-in support for plotting interactive charts, rendering pandas DataFrames, hot-reloading code modifications, and session state tracking.
*   **Alternatives:** React.js, Vue.js, Dash. (React/Vue require separating the frontend and writing JS/TS; Dash is heavier and slower to prototype than Streamlit).

### FastAPI
*   **Purpose:** Backend REST API service.
*   **Why Selected:** High performance, asynchronous capability, automatic OpenAPI/Swagger documentation generation, and native integration with Pydantic.
*   **Benefits:** Quick development of robust JSON endpoints, type-safety, and very low latency overhead.
*   **Alternatives:** Flask, Django REST Framework. (Flask lacks automatic OpenAPI generation and async support out-of-the-box; Django is too bloated for a microservice API).

### Uvicorn
*   **Purpose:** ASGI web server to run FastAPI.
*   **Why Selected:** High-speed lightning-fast server implementation.
*   **Benefits:** Supports ASGI standards, hot reloading, and handles concurrency efficiently.
*   **Alternatives:** Gunicorn, Hypercorn.

---

## 3. Databases & ORM

### PostgreSQL (Dockerized)
*   **Purpose:** Primary relational database holding analytical datasets (Placement records, Spotify tracks).
*   **Why Selected:** Enterprise-grade open-source relational database supporting advanced SQL operations, indexing, constraints, and standard query syntax.
*   **Benefits:** Robust relational modeling, high performance with indexing, and compatibility with standard database drivers.
*   **Alternatives:** MySQL, SQLite, MongoDB. (MySQL lacks PostgreSQL's advanced analytic and window function capabilities; SQLite is single-user; MongoDB is NoSQL and doesn't fit standard relational text-to-SQL tasks).

### SQLite (In-Memory Fallback)
*   **Purpose:** Local fallback database running in memory when PostgreSQL is offline.
*   **Why Selected:** No configuration required, fits within Python standard library.
*   **Benefits:** Zero latency, runs instantly on any machine, enabling robust mock data testing.
*   **Alternatives:** H2, Derby.

### SQLAlchemy
*   **Purpose:** Database connection engine and metadata schema inspection.
*   **Why Selected:** The premier SQL toolkit and Object-Relational Mapper for Python.
*   **Benefits:** Dialect-independent execution, connection pooling, and metadata inspection tools (like `inspect` to check columns and types).
*   **Alternatives:** psycopg2 (directly), Django ORM. (psycopg2 lacks high-level schema inspection helpers; Django ORM is coupled to Django).

---

## 4. Libraries & APIs

### pandas
*   **Purpose:** Data transformation and execution interface.
*   **Why Selected:** Standard library for data manipulation in Python.
*   **Benefits:** Simplifies loading query results, handles schema conversions, and interfaces natively with Plotly.
*   **Alternatives:** Polars, Dask.

### Plotly
*   **Purpose:** Rendering interactive analytical visualizations.
*   **Why Selected:** Generates highly customizable, beautiful interactive charts (pie, line, bar) natively in web frameworks.
*   **Benefits:** Support for zoom, tooltips, panning, and responsive styling.
*   **Alternatives:** Matplotlib, Seaborn, Chart.js. (Matplotlib/Seaborn generate static images; Chart.js requires JavaScript integration).

### google-genai
*   **Purpose:** Official Google GenAI SDK for Gemini models integration.
*   **Why Selected:** Direct access to Gemini 1.5/2.5 Flash models for planning, insight generation, and recommendations.
*   **Benefits:** Structured outputs, native safety checks, and high context window sizes.
*   **Alternatives:** langchain, llama-index. (Langchain is overly complex with wrapper overhead; calling SDK directly is more reliable).

### requests
*   **Purpose:** Calling OpenCode API (`north-mini-code-free`) over HTTP.
*   **Why Selected:** Bypasses Cloudflare limits that block raw urllib requests, and is standard for REST calls in Python.
*   **Benefits:** Simple interface, timeout controls, and JSON serialization.
*   **Alternatives:** HTTPX, urllib3.

---

## 5. Development & Testing Tools

### pytest
*   **Purpose:** Unit and integration testing.
*   **Why Selected:** De-facto testing framework for Python.
*   **Benefits:** Simplified assertions, support for fixtures, and fast execution.
*   **Alternatives:** unittest.

### Docker & Docker Compose
*   **Purpose:** Relational database isolation and packaging.
*   **Why Selected:** Guarantees environment parity across local and cloud targets.
*   **Benefits:** Single-command setup, isolated volumes, and predictable networking.
*   **Alternatives:** Vagrant, manual database install.
