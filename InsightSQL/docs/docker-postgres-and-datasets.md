# Docker PostgreSQL and Dynamic Datasets

This project now supports a proper PostgreSQL workflow through Docker and a Hugging Face dataset loader.

## Recommended Dataset Source

Use:

```text
Krooz/Campus_Recruitment_CSV
```

Why this is the best Hugging Face fit:

- It is public and accessible through the Hugging Face Dataset Viewer API.
- It has richer placement predictors than the tiny CGPA-only datasets.
- It includes `CGPA`, `Internships`, `Projects`, `AptitudeTestScore`, `SoftSkillsRating`, `SSC_Marks`, `HSC_Marks`, `PlacementTraining`, and `PlacementStatus`.

Important limitation:

The dataset does not include company, branch, or salary package. The loader handles this by storing raw source rows and deriving normalized demo placement records for the existing app schema.

Other candidates found:

- `harshiv/placement`: simple placement prediction data with internships, CGPA, backlogs, and placed/not placed.
- `ShaikhMudassir7/Placement-Data`: small CGPA/IQ/placement dataset.
- Kaggle has some richer salary/package datasets, but Kaggle usually requires account/API authentication.

## Start PostgreSQL With Docker

From the project root:

```powershell
cd "C:\Users\HP PC\Documents\sql\InsightSQL"
docker compose up -d postgres
```

This starts a PostgreSQL 16 container and initializes the database using:

```text
database/schema.sql
database/sample_data.sql
```

Connection string:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql
```

Check status:

```powershell
docker compose ps
```

View logs:

```powershell
docker compose logs postgres
```

## Load Hugging Face Data

Install Python dependencies first:

```powershell
pip install -r requirements.txt
```

Load the default dataset:

```powershell
python scripts/load_huggingface_dataset.py --replace --limit 500
```

What this does:

- Fetches rows from `Krooz/Campus_Recruitment_CSV`.
- Stores original source rows in `raw_hf_placement_records`.
- Rebuilds `students`, `companies`, and `placements`.
- Uses year `2025` for generated placement records.
- Keeps company/package values deterministic for repeatable analytics.

Load another Hugging Face dataset:

```powershell
python scripts/load_huggingface_dataset.py --dataset harshiv/placement --config default --split train --replace --limit 500
```

## Run the App

```powershell
streamlit run app.py
```

Ask:

```text
Which branch had the highest average placement package in 2025?
```

The app will now analyze PostgreSQL data from Docker.

## Query PostgreSQL Directly

Open `psql` inside Docker:

```powershell
docker compose exec postgres psql -U postgres -d insightsql
```

Example checks:

```sql
SELECT COUNT(*) FROM students;
SELECT COUNT(*) FROM placements;
SELECT COUNT(*) FROM raw_hf_placement_records;

SELECT students.branch, ROUND(AVG(companies.package), 2) AS average_package
FROM students
JOIN placements ON students.student_id = placements.student_id
JOIN companies ON placements.company_id = companies.company_id
WHERE placements.year = 2025
GROUP BY students.branch
ORDER BY average_package DESC;
```

## Reset Everything

Stop and remove the database volume:

```powershell
docker compose down -v
```

Start fresh:

```powershell
docker compose up -d postgres
```

Reload Hugging Face data:

```powershell
python scripts/load_huggingface_dataset.py --replace --limit 500
```

