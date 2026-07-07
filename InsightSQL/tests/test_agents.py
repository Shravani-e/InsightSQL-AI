from __future__ import annotations

import pandas as pd

from agents.correction_agent import SQLCorrectionAgent
from agents.insight_agent import InsightAgent
from agents.planner_agent import QueryPlannerAgent
from agents.schema_agent import SchemaAgent
from agents.sql_agent import SQLGenerationAgent
from agents.validator_agent import SQLValidationAgent
from agents.visualization_agent import VisualizationAgent
from utils.db import ColumnInfo, TableInfo


def sample_schema() -> dict[str, TableInfo]:
    return {
        "students": TableInfo(
            name="students",
            columns=[
                ColumnInfo("student_id", "INTEGER", False, True),
                ColumnInfo("name", "VARCHAR", False),
                ColumnInfo("branch", "VARCHAR", False),
                ColumnInfo("cgpa", "NUMERIC", False),
                ColumnInfo("skills", "TEXT", True),
            ],
            foreign_keys=[],
        ),
        "companies": TableInfo(
            name="companies",
            columns=[
                ColumnInfo("company_id", "INTEGER", False, True),
                ColumnInfo("company_name", "VARCHAR", False),
                ColumnInfo("package", "NUMERIC", False),
            ],
            foreign_keys=[],
        ),
        "placements": TableInfo(
            name="placements",
            columns=[
                ColumnInfo("placement_id", "INTEGER", False, True),
                ColumnInfo("student_id", "INTEGER", False),
                ColumnInfo("company_id", "INTEGER", False),
                ColumnInfo("year", "INTEGER", False),
            ],
            foreign_keys=[],
        ),
    }


def test_schema_agent_selects_placement_tables() -> None:
    agent = SchemaAgent(sample_schema())
    relevant = agent.run("Which branch had the highest average placement package in 2025?")
    assert set(relevant) == {"students", "companies", "placements"}


def test_planner_generates_average_package_plan() -> None:
    plan = QueryPlannerAgent().run(
        "Which branch had the highest average placement package in 2025?",
        ["students", "companies", "placements"],
    )
    assert plan.limit == 1
    assert "placements.year = 2025" in plan.filters
    assert "students.branch" in plan.group_by


def test_sql_generation_fallback_for_average_package() -> None:
    plan = QueryPlannerAgent().run(
        "Which branch had the highest average placement package in 2025?",
        ["students", "companies", "placements"],
    )
    sql = SQLGenerationAgent().run(plan, "")
    assert "AVG(companies.package)" in sql
    assert "WHERE placements.year = 2025" in sql
    assert sql.endswith("LIMIT 1")


def test_planner_handles_companies_in_placements_question() -> None:
    plan = QueryPlannerAgent().run(
        "what all companies are in placements?",
        ["students", "companies", "placements"],
    )
    assert plan.tables == ["placements", "companies"]
    assert "companies.company_name" in plan.metrics
    assert "COUNT(placements.placement_id) AS placement_count" in plan.metrics


def test_sql_generation_lists_companies_in_placements() -> None:
    plan = QueryPlannerAgent().run(
        "what all companies are in placements?",
        ["students", "companies", "placements"],
    )
    sql = SQLGenerationAgent().run(plan, "")
    assert "FROM placements" in sql
    assert "JOIN companies ON placements.company_id = companies.company_id" in sql
    assert "companies.company_name" in sql
    assert "placement_count" in sql


def test_validator_accepts_generated_sql() -> None:
    schema = sample_schema()
    plan = QueryPlannerAgent().run(
        "Which branch had the highest average placement package in 2025?",
        list(schema),
    )
    sql = SQLGenerationAgent().run(plan, SchemaAgent.format_schema(schema))
    report = SQLValidationAgent(schema).run(sql)
    assert report.valid
    assert report.errors == []


def test_validator_detects_invalid_column() -> None:
    report = SQLValidationAgent(sample_schema()).run(
        "SELECT students.department FROM students"
    )
    assert not report.valid
    assert "invalid_column" in report.categories


def test_correction_regenerates_valid_sql() -> None:
    schema = sample_schema()
    plan = QueryPlannerAgent().run(
        "Which branch had the highest average placement package in 2025?",
        list(schema),
    )
    validator = SQLValidationAgent(schema)
    invalid_sql = "SELECT students.department FROM students"
    report = validator.run(invalid_sql)
    corrected = SQLCorrectionAgent(SQLGenerationAgent()).run(
        invalid_sql,
        report,
        plan,
        SchemaAgent.format_schema(schema),
    )
    assert validator.run(corrected).valid


def test_visualization_agent_returns_bar_chart() -> None:
    frame = pd.DataFrame(
        {"branch": ["CSE", "ECE"], "average_package": [37.33, 21.0]}
    )
    figure = VisualizationAgent().run(frame, "Average package by branch")
    assert figure is not None
    assert figure.data[0].type == "bar"


def test_insight_agent_compares_top_two_rows() -> None:
    frame = pd.DataFrame(
        {"branch": ["CSE", "ECE"], "average_package": [37.33, 21.0]}
    )
    insight = InsightAgent().run(frame, "Average package by branch")
    assert "CSE leads" in insight
    assert "outperforms ECE" in insight


def test_insight_agent_uses_placement_count_for_company_list() -> None:
    frame = pd.DataFrame(
        {
            "company_name": ["Google", "Microsoft"],
            "package": [42.0, 38.0],
            "placement_count": [16, 47],
        }
    )
    insight = InsightAgent().run(frame, "what all companies are in placements?")
    assert "Microsoft leads" in insight
    assert "placement count" in insight
