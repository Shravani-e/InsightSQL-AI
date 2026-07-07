# Deployment Guide 🌐

This document outlines deployment configurations for host environments, production configurations, containerized services (Docker), cloud infrastructure, monitoring, and log rotation.

---

## 1. Local & Staging Environment

### Setup Sequence
1.  **Code Check:** Clone repository and check out target branches.
2.  **Environment Setup:** Initialize standard Python virtual environment:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```
3.  **Local Database:** Run PostgreSQL container or service, configure host credentials in `.env`, and populate schemas using:
    ```bash
    python scripts/init_schema.py
    ```

---

## 2. Docker & Containerized Deployment
Docker Compose is the recommended path for bundling PostgreSQL alongside the application layers.

### Configuration (`docker-compose.yml`)
The composition file defines the database service:
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:16
    container_name: insightsql-postgres
    restart: always
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: insightsql
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./database/schema.sql:/docker-entrypoint-initdb.d/1-schema.sql
      - ./database/sample_data.sql:/docker-entrypoint-initdb.d/2-sample-data.sql

volumes:
  pgdata:
```

### Production Deployment Command
Run services in detached background daemon mode:
```bash
docker compose up -d postgres
```

---

## 3. Production & Cloud Deployments (AWS/GCP/Azure)

### Application Service Layer
For cloud scale, separate the stateful database layer from the stateless applications:
*   **Database Service:** Migrate from local Docker containers to fully managed relational database services such as **Amazon RDS** or **GCP Cloud SQL** for high availability and automatic backups.
*   **Application Services:** Run the Streamlit and FastAPI instances on serverless container hosts:
    *   **AWS:** Deploy containers using ECS (Elastic Container Service) with AWS Fargate.
    *   **GCP:** Deploy using Google Cloud Run for automatic horizontal scaling.
*   **Networking:** Deploy services behind an Application Load Balancer (ALB) or Nginx reverse proxy. Ensure TLS termination (HTTPS) using domain certificates.

### Build Process (Dockerizing Applications)
Create a `Dockerfile` for the application runner:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8501 8000
# Run Streamlit or FastAPI depending on task configuration
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

---

## 4. Monitoring & Logging

### Health Endpoints
*   Implement standard health probes calling `GET http://<host>:8000/health` on FastAPI to check backend status.
*   Configure container orchestration (Kubernetes or Cloud Run) to perform periodic liveness and readiness checks on this endpoint.

### Application Logging
*   All backend execution steps and agent runs are printed to stdout/stderr.
*   In cloud deployments, configure logging drivers (e.g., **AWS CloudWatch Logs** or **GCP Cloud Logging**) to capture the container standard output streams.
*   Ensure sensitive customer query parameters or raw database tuples are stripped from log lines before printing to log destinations.
