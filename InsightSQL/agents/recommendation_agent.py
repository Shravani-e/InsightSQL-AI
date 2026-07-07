"""Recommendation agent — structured analysis with reasons and actionable steps."""

from __future__ import annotations

import json
import logging
import re
from typing import Protocol

import pandas as pd

from .models import Recommendation

logger = logging.getLogger(__name__)


class GenerativeModel(Protocol):
    """Minimal protocol for an LLM client."""

    def generate_content(self, prompt: str) -> object:
        ...


class RecommendationAgent:
    """Generates structured recommendations: finding → reasons → actions.

    Analyzes the actual result data (columns, values, shape) to produce
    context-aware recommendations rather than relying on question keywords alone.
    """

    def __init__(self, model: GenerativeModel | None = None) -> None:
        self.model = model

    def run(
        self,
        dataframe: pd.DataFrame,
        question: str,
        insight: str,
        tables_used: list[str],
        schema_context: str = "",
    ) -> Recommendation:
        """Return a structured Recommendation."""
        if dataframe.empty:
            return Recommendation(
                finding="No data was returned for this query.",
                reasons=["The query filters may be too restrictive.", "The relevant data may not exist in the database."],
                actions=["Try broadening the query.", "Check if the dataset has been loaded."],
            )

        # Try Gemini-powered recommendation.
        if self.model is not None:
            gemini_rec = self._gemini_recommendation(dataframe, question, insight, schema_context)
            if gemini_rec:
                return gemini_rec

        # Data-driven deterministic fallback.
        return self._deterministic_recommendation(dataframe, question, insight, tables_used)

    # ------------------------------------------------------------------
    # Gemini-powered
    # ------------------------------------------------------------------

    def _gemini_recommendation(
        self,
        dataframe: pd.DataFrame,
        question: str,
        insight: str,
        schema_context: str,
    ) -> Recommendation | None:
        """Ask Gemini for structured analysis."""
        sample = dataframe.head(15)
        data_str = sample.to_string(index=False)

        prompt = (
            "You are a senior data analyst. Given a question, its results, and the insight, "
            "produce a structured analysis in EXACTLY this JSON format:\n"
            "{\n"
            '  "finding": "One sentence summary of the key finding",\n'
            '  "reasons": ["reason 1", "reason 2", "reason 3"],\n'
            '  "actions": ["actionable recommendation 1", "recommendation 2", "recommendation 3"],\n'
            '  "follow_ups": ["follow-up question 1", "follow-up question 2"]\n'
            "}\n\n"
            "Rules:\n"
            "- The finding should state WHAT the data shows with specific values.\n"
            "- Reasons should explain WHY this result occurred (data-driven hypotheses).\n"
            "- Actions should be concrete, actionable business recommendations.\n"
            "- Follow-ups should be natural next questions to explore.\n"
            "- Keep each item under 15 words.\n"
            "- Return ONLY the JSON object, no markdown.\n\n"
            f"Question: {question}\n"
            f"Insight: {insight}\n\n"
            f"Data ({len(dataframe)} rows, showing top {len(sample)}):\n{data_str}\n\n"
            "JSON:"
        )
        try:
            response = self.model.generate_content(prompt)
            text = (getattr(response, "text", "") or "").strip()
            parsed = _parse_json(text)
            if parsed:
                return Recommendation(
                    finding=parsed.get("finding", insight),
                    reasons=parsed.get("reasons", [])[:4],
                    actions=parsed.get("actions", [])[:4],
                    follow_ups=parsed.get("follow_ups", [])[:3],
                )
        except Exception as exc:
            logger.warning("Gemini recommendation failed: %s", exc)
        return None

    # ------------------------------------------------------------------
    # Data-driven deterministic fallback
    # ------------------------------------------------------------------

    def _deterministic_recommendation(
        self,
        dataframe: pd.DataFrame,
        question: str,
        insight: str,
        tables_used: list[str],
    ) -> Recommendation:
        """Generate recommendations based on actual result data, not just keywords."""
        lowered = question.lower()
        table_set = set(tables_used)
        columns = set(c.lower() for c in dataframe.columns)

        # Build a smart finding from the actual data.
        finding = _build_finding(dataframe, lowered)

        # Detect the domain from tables and generate appropriate recommendations.
        if table_set & {"students", "placements", "companies"}:
            return self._placement_recommendation(dataframe, lowered, columns, finding)
        elif table_set & {"tracks", "artists", "genres"}:
            return self._spotify_recommendation(dataframe, lowered, columns, finding)
        else:
            return self._generic_recommendation(dataframe, lowered, columns, finding)

    def _placement_recommendation(
        self, df: pd.DataFrame, question: str, columns: set[str], finding: str,
    ) -> Recommendation:
        """Placement-specific recommendations based on result columns."""
        is_negative = any(w in question for w in {"lowest", "worst", "bottom", "least"})
        is_positive = any(w in question for w in {"highest", "best", "top", "most"})

        if "average_package" in columns or "package" in columns:
            if is_negative:
                return Recommendation(
                    finding=finding,
                    reasons=[
                        "Lower internship and industry exposure in this branch",
                        "Fewer students with in-demand technical skills",
                        "Limited company partnerships targeting this branch",
                    ],
                    actions=[
                        "Increase internship and co-op programs for this branch",
                        "Conduct targeted coding bootcamps and skill workshops",
                        "Establish new industry partnerships and MoUs",
                        "Provide dedicated placement training and mock interviews",
                    ],
                    follow_ups=[
                        "Which branch had the highest average placement package?",
                        "What skills do top-placed students in other branches have?",
                    ],
                )
            elif is_positive:
                return Recommendation(
                    finding=finding,
                    reasons=[
                        "Strong curriculum aligned with current industry demands",
                        "Higher student participation in coding competitions and hackathons",
                        "Better faculty mentorship and alumni network connections",
                    ],
                    actions=[
                        "Share best practices with underperforming branches",
                        "Scale successful programs across the institution",
                        "Increase advanced electives and specialization tracks",
                    ],
                    follow_ups=[
                        "Which branch had the lowest average placement package?",
                        "What are the top 5 companies hiring from this branch?",
                    ],
                )
            else:
                return Recommendation(
                    finding=finding,
                    reasons=[
                        "Package differences reflect varying industry demand per branch",
                        "Company hiring budgets vary by role type and specialization",
                    ],
                    actions=[
                        "Focus upskilling in branches with lower average packages",
                        "Target companies offering higher packages for campus drives",
                    ],
                    follow_ups=[
                        "Which branch had the highest average placement package?",
                        "Which companies offer the best packages?",
                    ],
                )

        if "hire_count" in columns or "placement_count" in columns:
            return Recommendation(
                finding=finding,
                reasons=[
                    "Hiring volume depends on company headcount needs and branch fit",
                    "Repeat recruiters tend to hire more from familiar branches",
                ],
                actions=[
                    "Strengthen relationships with top-hiring companies",
                    "Prepare students for specific company hiring processes",
                    "Track year-over-year hiring trends per company",
                ],
                follow_ups=[
                    "Which branch do top companies prefer hiring from?",
                    "Average package offered by each company",
                ],
            )

        if "cgpa" in columns:
            return Recommendation(
                finding=finding,
                reasons=[
                    "Higher CGPA correlates with access to premium company shortlists",
                    "Some companies set strict CGPA cutoffs during screening",
                ],
                actions=[
                    "Help students below cutoff improve through remedial programs",
                    "Negotiate with companies to consider project experience alongside CGPA",
                ],
                follow_ups=[
                    "What is the average CGPA of placed vs unplaced students?",
                    "Do higher CGPA students get better packages?",
                ],
            )

        # Generic placement fallback
        return Recommendation(
            finding=finding,
            reasons=["Placement outcomes depend on skills, CGPA, and market conditions."],
            actions=["Analyze branch-wise trends for targeted improvement."],
            follow_ups=["Which branch had the highest average placement package?", "Top 10 recruiters by hires"],
        )

    def _spotify_recommendation(
        self, df: pd.DataFrame, question: str, columns: set[str], finding: str,
    ) -> Recommendation:
        """Spotify-specific recommendations based on result columns."""

        if "avg_popularity" in columns or ("popularity" in columns and "genre_name" in columns):
            return Recommendation(
                finding=finding,
                reasons=[
                    "Genre popularity reflects current listener preferences and trends",
                    "Regional genres (Indian, Mandopop) show strong niche listener loyalty",
                    "Mainstream genres face more competition, diluting average popularity",
                ],
                actions=[
                    "Feature high-popularity genres more prominently in discovery playlists",
                    "Invest in artist development within trending genre categories",
                    "Create cross-genre playlists mixing popular and emerging styles",
                ],
                follow_ups=[
                    "Which artists are most popular in the top genre?",
                    "Compare danceability and energy across the top 5 genres",
                ],
            )

        if "track_count" in columns or ("artist_name" in columns and len(df) <= 5):
            return Recommendation(
                finding=finding,
                reasons=[
                    "Prolific artists build larger catalogs through consistent releases",
                    "Some artists span multiple genres, increasing their track count",
                    "Legacy artists accumulate tracks over longer careers",
                ],
                actions=[
                    "Feature prolific artists in 'deep dive' or discography playlists",
                    "Analyze if high track count correlates with higher popularity",
                    "Identify emerging artists with fast-growing catalogs",
                ],
                follow_ups=[
                    "What genres does the top artist produce tracks in?",
                    "Which artist has the highest average track popularity?",
                ],
            )

        if any(c in columns for c in {"avg_danceability", "danceability", "avg_energy", "energy"}):
            return Recommendation(
                finding=finding,
                reasons=[
                    "Danceability and energy are key factors in playlist curation",
                    "High-energy genres are popular for workout and party playlists",
                ],
                actions=[
                    "Use audio features to auto-generate mood-based playlists",
                    "Recommend high-danceability tracks for fitness and party contexts",
                ],
                follow_ups=[
                    "Which genre has the highest average energy?",
                    "What are the most danceable tracks overall?",
                ],
            )

        if "avg_tempo" in columns or "tempo" in columns:
            return Recommendation(
                finding=finding,
                reasons=[
                    "Tempo defines the pace and mood of a genre",
                    "Faster tempos are common in dance, punk, and electronic genres",
                ],
                actions=[
                    "Create tempo-based playlists (e.g., chill, workout, party)",
                    "Analyze tempo preferences by listener demographics",
                ],
                follow_ups=[
                    "Which genre has the most tracks above 140 BPM?",
                    "Show average tempo vs popularity for each genre",
                ],
            )

        if "track_name" in columns:
            return Recommendation(
                finding=finding,
                reasons=[
                    "Track popularity is driven by artist fame, release timing, and virality",
                    "Explicit tracks may have higher engagement in certain demographics",
                ],
                actions=[
                    "Feature trending tracks in editorial playlists",
                    "Analyze what audio features the top tracks share",
                ],
                follow_ups=[
                    "What audio features do the top 10 tracks have in common?",
                    "Which genres produce the most popular individual tracks?",
                ],
            )

        if "genre_name" in columns and len(df) > 3:
            return Recommendation(
                finding=finding,
                reasons=[
                    "Genre diversity in the database reflects catalog breadth",
                    "Some genres have more tracks due to higher artist output",
                ],
                actions=[
                    "Ensure balanced genre representation in recommendation algorithms",
                    "Identify underrepresented genres to expand the catalog",
                ],
                follow_ups=[
                    "Which genre has the most tracks?",
                    "What is the average popularity across all genres?",
                ],
            )

        # Generic Spotify fallback
        return Recommendation(
            finding=finding,
            reasons=["Audio features and metadata drive music discovery patterns."],
            actions=["Use data-driven insights to improve playlist curation."],
            follow_ups=["What are the top 5 genres by popularity?", "Which artist has the most tracks?"],
        )

    def _generic_recommendation(
        self, df: pd.DataFrame, question: str, columns: set[str], finding: str,
    ) -> Recommendation:
        """Generic fallback for unknown datasets."""
        return Recommendation(
            finding=finding,
            reasons=["The result reflects patterns in the underlying data."],
            actions=["Explore related metrics for deeper analysis.", "Compare results across different categories."],
            follow_ups=["Break this down by a different dimension.", "Show the trend over time."],
        )


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _build_finding(dataframe: pd.DataFrame, question: str) -> str:
    """Build a concise, data-driven finding from the actual result."""
    if dataframe.empty:
        return "No matching records found."

    # Identify label column (first non-numeric, non-ID column).
    label_col = _find_label_column(dataframe)
    metric_col = _find_metric_column(dataframe, question)

    if label_col and metric_col and len(dataframe) >= 1:
        top_label = dataframe.iloc[0][label_col]
        top_value = dataframe.iloc[0][metric_col]
        metric_name = metric_col.replace("_", " ")

        # Detect direction from question.
        is_negative = any(w in question for w in {"lowest", "worst", "bottom", "least", "minimum"})
        direction = "lowest" if is_negative else "highest"

        if len(dataframe) == 1:
            return f"{top_label} has the {direction} {metric_name} at {_fmt(top_value)}."
        elif len(dataframe) >= 2:
            second_label = dataframe.iloc[1][label_col]
            second_value = dataframe.iloc[1][metric_col]
            return (
                f"{top_label} leads with {metric_name} of {_fmt(top_value)}, "
                f"followed by {second_label} at {_fmt(second_value)}."
            )

    # Fallback: just describe the result size.
    return f"The query returned {len(dataframe)} result(s) across {len(dataframe.columns)} columns."


def _find_label_column(dataframe: pd.DataFrame) -> str | None:
    """Find the best column to use as a human-readable label."""
    # Prefer name-like columns.
    name_cols = [c for c in dataframe.columns if any(
        word in c.lower() for word in {"name", "branch", "genre", "artist", "track", "company"}
    )]
    if name_cols:
        return name_cols[0]

    # First non-numeric, non-ID column.
    for col in dataframe.columns:
        if col.lower().endswith("_id") or col.lower() in {"unnamed: 0", "key", "mode"}:
            continue
        if dataframe[col].dtype == "object":
            return col

    # Last resort: first column if it's not an ID.
    first = dataframe.columns[0]
    if not first.lower().endswith("_id"):
        return first
    return None


def _find_metric_column(dataframe: pd.DataFrame, question: str) -> str | None:
    """Find the most relevant numeric column for the finding."""
    numeric_cols = list(dataframe.select_dtypes(include="number").columns)
    if not numeric_cols:
        return None

    # Skip ID-like and irrelevant columns.
    skip = {"_id", "unnamed", "key", "mode", "time_signature"}
    good_cols = [c for c in numeric_cols if not any(s in c.lower() for s in skip)]
    if not good_cols:
        return numeric_cols[0]

    # Match question keywords to column names.
    for col in good_cols:
        col_words = col.lower().replace("_", " ").split()
        if any(word in question for word in col_words):
            return col

    # Prefer aggregate-looking columns (avg_, count, total, etc.)
    for col in good_cols:
        cl = col.lower()
        if cl.startswith("avg") or "average" in cl or "count" in cl or "total" in cl or "sum" in cl:
            return col

    return good_cols[0]


def _fmt(value: object) -> str:
    """Format a numeric value for display."""
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _parse_json(text: str) -> dict | None:
    """Extract a JSON object from LLM output."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except (json.JSONDecodeError, ValueError):
                pass
    return None
