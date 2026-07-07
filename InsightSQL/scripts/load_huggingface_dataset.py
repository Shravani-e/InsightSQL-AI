"""Load a Hugging Face placement dataset into PostgreSQL.

The default dataset is Krooz/Campus_Recruitment_CSV because it has richer
placement predictors than the tiny CGPA-only placement datasets on the Hub.
It does not include company, branch, or package columns, so this script stores
the original rows in raw_hf_placement_records and derives a deterministic
normalized placement dataset for the app's students/companies/placements schema.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


DATASET_SERVER = "https://datasets-server.huggingface.co"
DEFAULT_DATASET = "Krooz/Campus_Recruitment_CSV"
DEFAULT_CONFIG = "default"
DEFAULT_SPLIT = "train"

BRANCHES = ["CSE", "ECE", "IT", "ME", "EEE", "AI"]
COMPANIES = [
    ("Google", 42.0),
    ("Microsoft", 38.0),
    ("Amazon", 32.0),
    ("Qualcomm", 28.0),
    ("Deloitte", 14.0),
    ("TCS Digital", 12.0),
    ("Infosys", 9.5),
    ("Capgemini", 8.5),
]


@dataclass(frozen=True)
class DatasetRow:
    """One row from Hugging Face Dataset Viewer."""

    row_idx: int
    row: dict[str, Any]


def main() -> None:
    args = parse_args()
    rows = fetch_rows(
        dataset=args.dataset,
        config=args.config,
        split=args.split,
        limit=args.limit,
    )
    if not rows:
        raise RuntimeError("No rows were returned by the Hugging Face Dataset Viewer API.")

    engine = create_engine(args.database_url, pool_pre_ping=True)
    create_raw_table(engine)
    if args.replace:
        clear_existing_data(engine)

    insert_companies(engine)
    insert_rows(engine, rows, args.dataset, args.config, args.split)
    print(f"Loaded {len(rows)} Hugging Face rows from {args.dataset}/{args.split}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load HF placement data into InsightSQL PostgreSQL.")
    parser.add_argument("--dataset", default=os.getenv("HF_DATASET", DEFAULT_DATASET))
    parser.add_argument("--config", default=os.getenv("HF_CONFIG", DEFAULT_CONFIG))
    parser.add_argument("--split", default=os.getenv("HF_SPLIT", DEFAULT_SPLIT))
    parser.add_argument("--limit", type=int, default=int(os.getenv("HF_ROW_LIMIT", "500")))
    parser.add_argument("--replace", action="store_true", help="Clear existing app data before loading.")
    parser.add_argument(
        "--database-url",
        default=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql",
        ),
    )
    return parser.parse_args()


def fetch_rows(dataset: str, config: str, split: str, limit: int) -> list[DatasetRow]:
    """Fetch rows through the read-only Hugging Face Dataset Viewer API."""
    rows: list[DatasetRow] = []
    offset = 0
    page_size = 100
    while len(rows) < limit:
        length = min(page_size, limit - len(rows))
        payload = api_get(
            "/rows",
            {
                "dataset": dataset,
                "config": config,
                "split": split,
                "offset": offset,
                "length": length,
            },
        )
        page_rows = payload.get("rows", [])
        if not page_rows:
            break
        rows.extend(DatasetRow(row_idx=item["row_idx"], row=item["row"]) for item in page_rows)
        offset += len(page_rows)
        if len(page_rows) < length:
            break
    return rows


def api_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    query = urlencode(params)
    url = f"{DATASET_SERVER}{path}?{query}"
    with urlopen(url, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def create_raw_table(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS raw_hf_placement_records (
                    raw_id SERIAL PRIMARY KEY,
                    dataset_name VARCHAR(200) NOT NULL,
                    dataset_config VARCHAR(100) NOT NULL,
                    dataset_split VARCHAR(100) NOT NULL,
                    source_row_idx INTEGER NOT NULL,
                    cgpa NUMERIC(4, 2),
                    internships INTEGER,
                    projects INTEGER,
                    workshops_certifications INTEGER,
                    aptitude_test_score INTEGER,
                    soft_skills_rating NUMERIC(4, 2),
                    extracurricular_activities VARCHAR(10),
                    placement_training VARCHAR(10),
                    ssc_marks INTEGER,
                    hsc_marks INTEGER,
                    placement_status VARCHAR(30),
                    raw_payload JSONB NOT NULL,
                    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    UNIQUE (dataset_name, dataset_config, dataset_split, source_row_idx)
                )
                """
            )
        )


def clear_existing_data(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                TRUNCATE TABLE
                    raw_hf_placement_records,
                    placements,
                    students,
                    companies
                RESTART IDENTITY CASCADE
                """
            )
        )


def insert_companies(engine: Engine) -> None:
    with engine.begin() as connection:
        for company_id, (company_name, package) in enumerate(COMPANIES, start=1):
            connection.execute(
                text(
                    """
                    INSERT INTO companies (company_id, company_name, package)
                    VALUES (:company_id, :company_name, :package)
                    ON CONFLICT (company_id) DO UPDATE
                    SET company_name = EXCLUDED.company_name,
                        package = EXCLUDED.package
                    """
                ),
                {"company_id": company_id, "company_name": company_name, "package": package},
            )
        connection.execute(text("SELECT setval('companies_company_id_seq', (SELECT MAX(company_id) FROM companies))"))


def insert_rows(engine: Engine, rows: list[DatasetRow], dataset: str, config: str, split: str) -> None:
    with engine.begin() as connection:
        for item in rows:
            row = item.row
            student_id = item.row_idx + 1
            cgpa = number(row.get("CGPA") or row.get("cgpa"), default=0.0)
            placed = str(row.get("PlacementStatus") or row.get("placement") or row.get("PlacedOrNot")).lower()
            is_placed = placed in {"placed", "1", "true", "yes"}
            branch = derive_branch(row, item.row_idx)
            company_id = derive_company_id(cgpa, item.row_idx) if is_placed else None
            skills = derive_skills(row)

            connection.execute(
                text(
                    """
                    INSERT INTO raw_hf_placement_records (
                        dataset_name,
                        dataset_config,
                        dataset_split,
                        source_row_idx,
                        cgpa,
                        internships,
                        projects,
                        workshops_certifications,
                        aptitude_test_score,
                        soft_skills_rating,
                        extracurricular_activities,
                        placement_training,
                        ssc_marks,
                        hsc_marks,
                        placement_status,
                        raw_payload
                    )
                    VALUES (
                        :dataset_name,
                        :dataset_config,
                        :dataset_split,
                        :source_row_idx,
                        :cgpa,
                        :internships,
                        :projects,
                        :workshops_certifications,
                        :aptitude_test_score,
                        :soft_skills_rating,
                        :extracurricular_activities,
                        :placement_training,
                        :ssc_marks,
                        :hsc_marks,
                        :placement_status,
                        CAST(:raw_payload AS JSONB)
                    )
                    ON CONFLICT (dataset_name, dataset_config, dataset_split, source_row_idx)
                    DO UPDATE SET raw_payload = EXCLUDED.raw_payload
                    """
                ),
                {
                    "dataset_name": dataset,
                    "dataset_config": config,
                    "dataset_split": split,
                    "source_row_idx": item.row_idx,
                    "cgpa": cgpa,
                    "internships": integer(row.get("Internships")),
                    "projects": integer(row.get("Projects")),
                    "workshops_certifications": integer(row.get("Workshops/Certifications")),
                    "aptitude_test_score": integer(row.get("AptitudeTestScore")),
                    "soft_skills_rating": number(row.get("SoftSkillsRating")),
                    "extracurricular_activities": row.get("ExtracurricularActivities"),
                    "placement_training": row.get("PlacementTraining"),
                    "ssc_marks": integer(row.get("SSC_Marks")),
                    "hsc_marks": integer(row.get("HSC_Marks")),
                    "placement_status": "Placed" if is_placed else "NotPlaced",
                    "raw_payload": json.dumps(row),
                },
            )

            connection.execute(
                text(
                    """
                    INSERT INTO students (student_id, name, branch, cgpa, skills)
                    VALUES (:student_id, :name, :branch, :cgpa, :skills)
                    ON CONFLICT (student_id) DO UPDATE
                    SET name = EXCLUDED.name,
                        branch = EXCLUDED.branch,
                        cgpa = EXCLUDED.cgpa,
                        skills = EXCLUDED.skills
                    """
                ),
                {
                    "student_id": student_id,
                    "name": f"HF Student {student_id}",
                    "branch": branch,
                    "cgpa": cgpa,
                    "skills": skills,
                },
            )

            if company_id is not None:
                connection.execute(
                    text(
                        """
                        INSERT INTO placements (student_id, company_id, year)
                        VALUES (:student_id, :company_id, :year)
                        ON CONFLICT (student_id, company_id, year) DO NOTHING
                        """
                    ),
                    {"student_id": student_id, "company_id": company_id, "year": 2025},
                )

        connection.execute(text("SELECT setval('students_student_id_seq', (SELECT MAX(student_id) FROM students))"))
        connection.execute(
            text(
                """
                SELECT setval(
                    'placements_placement_id_seq',
                    COALESCE((SELECT MAX(placement_id) FROM placements), 1)
                )
                """
            )
        )


def derive_branch(row: dict[str, Any], row_idx: int) -> str:
    score = integer(row.get("AptitudeTestScore"), default=60)
    cgpa = number(row.get("CGPA") or row.get("cgpa"), default=7.0)
    branch_index = int((score + math.floor(cgpa * 10) + row_idx) % len(BRANCHES))
    return BRANCHES[branch_index]


def derive_company_id(cgpa: float, row_idx: int) -> int:
    if cgpa >= 8.5:
        candidates = [1, 2, 3]
    elif cgpa >= 8.0:
        candidates = [2, 3, 4]
    elif cgpa >= 7.5:
        candidates = [4, 5, 6]
    else:
        candidates = [6, 7, 8]
    return candidates[row_idx % len(candidates)]


def derive_skills(row: dict[str, Any]) -> str:
    skills = []
    if integer(row.get("Projects")) >= 2:
        skills.append("Projects")
    if integer(row.get("Internships")) >= 1:
        skills.append("Internships")
    if str(row.get("PlacementTraining", "")).lower() == "yes":
        skills.append("Placement Training")
    if number(row.get("SoftSkillsRating"), default=0.0) >= 4.5:
        skills.append("Soft Skills")
    return ", ".join(skills) or "General Aptitude"


def integer(value: Any, default: int | None = None) -> int | None:
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def number(value: Any, default: float | None = None) -> float | None:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Failed to load Hugging Face dataset: {exc}", file=sys.stderr)
        raise
