# Installation Guide 🚀

This document provides complete instructions for setting up, installing, configuring, and starting the InsightSQL AI project locally.

---

## 1. Prerequisites

### Required Software
1.  **Python (>= 3.9, <= 3.13):** Core development language.
2.  **Docker Desktop (with Compose):** Recommended for hosting the PostgreSQL database container.
3.  **Git:** For repository cloning.

---

## 2. Installation Steps

### Step 1: Clone the Repository
Open a terminal (Command Prompt, PowerShell, or bash) and clone the codebase:
```bash
git clone <repository_url>
cd InsightSQL
```

### Step 2: Set Up Python Virtual Environment

#### Windows (Command Prompt / PowerShell)
```powershell
python -m venv .venv
# Activate in PowerShell:
.\.venv\Scripts\Activate.ps1
# Activate in CMD:
.\.venv\Scripts\activate.bat
```

#### macOS / Linux (bash / zsh)
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
Update package installer and load dependencies:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy the template `.env.example` file to `.env`:
```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```
Open `.env` in a text editor and fill in the required keys:
```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-sTbkOECsSxEkxaRPHLrpD0XT0OO5Cv37llsTS4Dt7tGZodLWA7cjYNnO4Bi29azi
DEEPSEEK_MODEL=north-mini-code-free
```

---

## 3. Database Setup

### Option A: PostgreSQL with Docker (Recommended)
This runs PostgreSQL inside a isolated container and automatically mounts schemas.
```bash
# Start container
docker compose up -d postgres

# Confirm it's healthy
docker compose ps
```

### Option B: Local PostgreSQL (Manual Setup)
If running a native Postgres installation (e.g. pgAdmin or PostgreSQL service):
1.  Ensure you have a user with credentials matching `.env` (or update your `.env` to match your local setup).
2.  Create the database using a terminal command or query:
    ```bash
    createdb -U postgres -h localhost -p 5432 insightsql
    ```
3.  Initialize the database schemas and sample records:
    ```bash
    python scripts/init_schema.py
    ```

---

## 4. Run Migrations & Load Datasets
Fetch and structure the mock data from Hugging Face APIs into the PostgreSQL database:
```bash
# Load Placement records (CGPA, Branch, Placements)
python scripts/load_huggingface_dataset.py --replace --limit 500

# Load Spotify Tracks (Genres, Danceability, Popularity)
python scripts/load_spotify_dataset.py --replace --limit 1000
```

---

## 5. Starting the Applications

### Launch Streamlit UI
Run the interactive dashboard:
```bash
streamlit run app.py
```
Open a browser and navigate to `http://localhost:8501`.

### Launch FastAPI Backend (Optional)
Run the REST API server:
```bash
uvicorn api:app --reload
```
The documentation endpoints are available at `http://127.0.0.1:8000/docs` (Swagger UI).
