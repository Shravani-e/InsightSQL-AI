"""Insight agent for concise analytical summaries — now with Gemini support."""

from __future__ import annotations

import logging
from typing import Protocol

import pandas as pd

logger = logging.getLogger(__name__)


class GenerativeModel(Protocol):
    """Minimal protocol for an LLM client."""

    def generate_content(self, prompt: str) -> object:
        ...


class InsightAgent:
    """Generates business-friendly insight text from query results.

    Uses Gemini when available for richer, more contextual insights.
    Falls back to deterministic comparison logic.
    """

    def __init__(self, model: GenerativeModel | None = None) -> None:
        self.model = model

    def run(self, dataframe: pd.DataFrame, question: str) -> str:
        """Return a concise insight for the result DataFrame."""
        if dataframe.empty:
            return "No matching records were found for this question."

        # Try Gemini-powered insight first.
        if self.model is not None:
            gemini_insight = self._gemini_insight(dataframe, question)
            if gemini_insight:
                return gemini_insight

        # Deterministic fallback.
        return self._deterministic_insight(dataframe, question)

    def _gemini_insight(self, dataframe: pd.DataFrame, question: str) -> str | None:
        """Ask Gemini for a concise analytical insight."""
        # Limit data sent to Gemini to avoid huge prompts.
        sample = dataframe.head(20)
        data_str = sample.to_string(index=False)

        prompt = (
            "You are a data analyst. Given a question and query results, write ONE concise "
            "business insight (2-3 sentences max). Be specific with numbers and percentages. "
            "Do NOT include any markdown, code, or formatting — just plain text.\n\n"
            f"Question: {question}\n\n"
            f"Results ({len(dataframe)} rows, showing top {len(sample)}):\n{data_str}\n\n"
            "Insight:"
        )
        try:
            response = self.model.generate_content(prompt)
            text = (getattr(response, "text", "") or "").strip()
            if text and len(text) > 10:
                # Remove markdown formatting if present.
                text = text.replace("**", "").replace("*", "")
                return text
        except Exception as exc:
            logger.warning("Gemini insight generation failed: %s", exc)
        return None

    def _deterministic_insight(self, dataframe: pd.DataFrame, question: str) -> str:
        """Generate a basic comparison-based insight without an LLM."""
        numeric_columns = list(dataframe.select_dtypes(include="number").columns)
        if not numeric_columns or len(dataframe.columns) < 2:
            return f"The query returned {len(dataframe)} matching record(s)."

        label_column = dataframe.columns[0]
        metric_column = _select_metric(dataframe, question, numeric_columns)
        sorted_df = dataframe.sort_values(metric_column, ascending=False).reset_index(drop=True)
        top_label = sorted_df.loc[0, label_column]
        top_value = sorted_df.loc[0, metric_column]

        if len(sorted_df) > 1:
            second_label = sorted_df.loc[1, label_column]
            second_value = sorted_df.loc[1, metric_column]
            if second_value:
                uplift = ((top_value - second_value) / second_value) * 100
                return (
                    f"{top_label} leads with {top_value:.2f} for {metric_column.replace('_', ' ')} "
                    f"and outperforms {second_label} by {uplift:.1f}%."
                )
        return f"{top_label} is the leading result with {top_value:.2f} for {metric_column.replace('_', ' ')}."


def _select_metric(dataframe: pd.DataFrame, question: str, numeric_columns: list[str]) -> str:
    lowered = question.lower()
    if "placement_count" in dataframe.columns and any(
        word in lowered for word in {"placement", "placements", "hired", "companies", "company"}
    ):
        return "placement_count"
    if "average_package" in dataframe.columns:
        return "average_package"
    if "package" in dataframe.columns and "package" in lowered:
        return "package"
    if "popularity" in dataframe.columns:
        return "popularity"
    if "hire_count" in dataframe.columns:
        return "hire_count"
    # Skip ID-like columns.
    non_id_cols = [c for c in numeric_columns if not c.endswith("_id") and c != "Unnamed: 0"]
    return non_id_cols[0] if non_id_cols else numeric_columns[0]
