"""Visualization agent for Plotly chart generation — works with any dataset."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
from plotly.graph_objs import Figure


class VisualizationAgent:
    """Creates charts based on result data shape and question context."""

    def run(self, dataframe: pd.DataFrame, question: str = "") -> Figure | None:
        """Return a Plotly figure or None when no chart is appropriate."""
        if dataframe.empty or len(dataframe.columns) < 2:
            return None

        numeric_columns = list(dataframe.select_dtypes(include="number").columns)
        if not numeric_columns:
            return None

        first_column = dataframe.columns[0]
        metric = _select_metric(dataframe, question, numeric_columns)
        lowered = question.lower()

        # Pie chart for distribution/percentage questions.
        if "percentage" in lowered or "distribution" in lowered or "share" in lowered:
            return px.pie(dataframe, names=first_column, values=metric, title=_title(question, "Distribution"))

        # Line chart for time-series data.
        if "year" in dataframe.columns or "date" in lowered or "trend" in lowered:
            x_column = "year" if "year" in dataframe.columns else first_column
            return px.line(dataframe, x=x_column, y=metric, markers=True, title=_title(question, "Trend"))

        # Default: bar chart.
        return px.bar(dataframe, x=first_column, y=metric, text=metric, title=_title(question, "Result"))


def _title(question: str, fallback: str) -> str:
    return question if question else fallback


def _select_metric(dataframe: pd.DataFrame, question: str, numeric_columns: list[str]) -> str:
    """Pick the most relevant numeric column to chart based on the question."""
    lowered = question.lower()

    # --- Placement-specific ---
    if "placement_count" in dataframe.columns and any(
        word in lowered for word in {"placement", "placements", "hired", "companies", "company"}
    ):
        return "placement_count"
    if "average_package" in dataframe.columns:
        return "average_package"
    if "hire_count" in dataframe.columns:
        return "hire_count"

    # --- Spotify-specific ---
    if "avg_popularity" in dataframe.columns:
        return "avg_popularity"
    if "track_count" in dataframe.columns:
        return "track_count"
    if "popularity" in dataframe.columns and "popular" in lowered:
        return "popularity"
    if "avg_danceability" in dataframe.columns:
        return "avg_danceability"
    if "avg_energy" in dataframe.columns:
        return "avg_energy"
    if "avg_tempo" in dataframe.columns:
        return "avg_tempo"

    # --- Generic: match question keywords to column names ---
    for col in numeric_columns:
        col_lower = col.lower().replace("_", " ")
        if any(word in lowered for word in col_lower.split()):
            return col

    # --- Fallback: skip ID-like columns ---
    non_id_cols = [
        c for c in numeric_columns
        if not c.endswith("_id") and c.lower() not in {"unnamed: 0", "key", "mode", "time_signature"}
    ]
    return non_id_cols[0] if non_id_cols else numeric_columns[0]
