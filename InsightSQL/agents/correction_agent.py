"""SQL correction agent using taxonomy-guided repair with Gemini support."""

from __future__ import annotations

import logging
from typing import Protocol

from .models import QueryPlan, ValidationReport
from .sql_agent import SQLGenerationAgent

logger = logging.getLogger(__name__)


class GenerativeModel(Protocol):
    """Minimal protocol for an LLM client."""

    def generate_content(self, prompt: str) -> object:
        ...


class SQLCorrectionAgent:
    """Repairs invalid SQL by regenerating from the original plan or using Gemini.

    Follows the SQL-of-Thought taxonomy-guided correction approach:
    - schema_missing → provide full schema context
    - invalid_column/table → strip bad references
    - wrong_join → regenerate with correct join hints
    - aggregation_error/groupby_missing → fix GROUP BY
    """

    def __init__(self, sql_agent: SQLGenerationAgent, model: GenerativeModel | None = None) -> None:
        self.sql_agent = sql_agent
        self.model = model

    def run(self, sql: str, report: ValidationReport, plan: QueryPlan, schema_context: str) -> str:
        """Return corrected SQL for validation or execution failures."""
        if report.valid:
            return sql

        # Try Gemini-powered correction first.
        if self.model is not None:
            corrected = self._gemini_correct(sql, report, plan, schema_context)
            if corrected:
                return corrected

        # Deterministic fallback.
        corrected = self.sql_agent._fallback_sql(plan)
        if "limit_missing" in report.categories and plan.limit and " limit " not in corrected.lower():
            corrected = f"{corrected.rstrip(';')} LIMIT {plan.limit}"
        return corrected

    def _gemini_correct(self, sql: str, report: ValidationReport, plan: QueryPlan, schema_context: str) -> str | None:
        """Ask Gemini to fix the SQL based on validation errors."""
        errors_str = "; ".join(report.errors) if report.errors else "Unknown validation error"
        categories_str = ", ".join(report.categories) if report.categories else "general"

        prompt = (
            "You are a PostgreSQL expert. The following SQL query has validation errors. "
            "Fix the query and return ONLY the corrected SQL — no markdown, no explanation.\n\n"
            f"Schema:\n{schema_context}\n\n"
            f"Original question: {plan.question}\n\n"
            f"Broken SQL:\n{sql}\n\n"
            f"Error categories: {categories_str}\n"
            f"Errors: {errors_str}\n\n"
            "Corrected SQL:"
        )
        try:
            response = self.model.generate_content(prompt)
            text = (getattr(response, "text", "") or "").strip()
            text = text.replace("```sql", "").replace("```", "").strip().rstrip(";")
            if text and text.upper().startswith("SELECT"):
                logger.info("Gemini corrected SQL: %s", text[:200])
                return text
        except Exception as exc:
            logger.warning("Gemini SQL correction failed: %s", exc)
        return None
