"""Query planner agent with Gemini-powered planning for arbitrary schemas."""

from __future__ import annotations

import json
import re
from typing import Protocol

from .models import QueryPlan


class GenerativeModel(Protocol):
    """Minimal protocol for an LLM client."""

    def generate_content(self, prompt: str) -> object:
        ...


class QueryPlannerAgent:
    """Builds a query plan from a user question and schema context.

    For recognised placement-schema patterns, uses deterministic logic.
    For everything else, delegates to Gemini so that *any* database
    schema can be queried dynamically.
    """

    def __init__(self, model: GenerativeModel | None = None) -> None:
        self.model = model

    def run(self, question: str, relevant_tables: list[str], schema_context: str = "") -> QueryPlan:
        """Produce a structured plan that downstream agents can convert to SQL."""
        lowered = question.lower()

        # --- Deterministic placement-schema plans (backward compat) ---
        deterministic = self._try_deterministic(question, lowered, relevant_tables)
        if deterministic is not None:
            return deterministic

        # --- Gemini-powered planning for arbitrary schemas ---
        if self.model and schema_context:
            return self._gemini_plan(question, schema_context, relevant_tables)

        # --- Generic fallback ---
        return QueryPlan(
            question=question,
            steps=[
                "Use relevant schema tables.",
                "Select columns that answer the question.",
                "Apply filters requested by the user.",
                "Return a concise result set.",
            ],
            tables=relevant_tables,
            limit=20,
        )

    # ------------------------------------------------------------------
    # Gemini planning
    # ------------------------------------------------------------------

    def _gemini_plan(self, question: str, schema_context: str, tables: list[str]) -> QueryPlan:
        """Ask Gemini to produce a structured query plan."""
        prompt = (
            "You are a SQL query planner. Given a database schema and a natural-language "
            "question, produce a JSON query plan. Respond with ONLY valid JSON, no markdown.\n\n"
            "Required JSON structure:\n"
            "{\n"
            '  "steps": ["step 1 description", "step 2", ...],\n'
            '  "tables": ["table1", "table2"],\n'
            '  "filters": ["column = value", ...],\n'
            '  "metrics": ["COUNT(*) AS cnt", "AVG(col) AS avg_col", ...],\n'
            '  "group_by": ["column1"],\n'
            '  "order_by": ["column1 DESC"],\n'
            '  "limit": null\n'
            "}\n\n"
            f"Schema:\n{schema_context}\n\n"
            f"Question: {question}\n\n"
            "Important:\n"
            "- Only reference tables and columns that exist in the schema above.\n"
            "- If the question asks for a list or 'all', set limit to null or a large number.\n"
            "- In metrics, use fully qualified column references (table.column).\n"
            "- Return ONLY the JSON object, nothing else."
        )
        try:
            response = self.model.generate_content(prompt)
            text = getattr(response, "text", "") or ""
            plan_dict = _parse_json(text)
            if plan_dict:
                return QueryPlan(
                    question=question,
                    steps=plan_dict.get("steps", ["Generate query from schema."]),
                    tables=plan_dict.get("tables", tables),
                    filters=plan_dict.get("filters", []),
                    metrics=plan_dict.get("metrics", []),
                    group_by=plan_dict.get("group_by", []),
                    order_by=plan_dict.get("order_by", []),
                    limit=plan_dict.get("limit"),
                )
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "API_KEY" in str(e) or "quota" in str(e).lower():
                raise
            pass
        # Fall through to generic plan on Gemini failure.
        return QueryPlan(
            question=question,
            steps=["Use relevant schema tables.", "Generate query from schema."],
            tables=tables,
            limit=20,
        )

    # ------------------------------------------------------------------
    # Deterministic placement-schema plans
    # ------------------------------------------------------------------

    def _try_deterministic(self, question: str, lowered: str, relevant_tables: list[str]) -> QueryPlan | None:
        """Return a deterministic plan for recognised placement patterns, or None."""
        year = _extract_year(lowered)
        branch = _extract_branch(lowered)

        if _is_placement_branch_query(lowered):
            filters = [f"placements.year = {year}"] if year else []
            wants_lowest = any(w in lowered for w in {"lowest", "minimum", "least", "worst", "bottom"})
            sort_dir = "ASC" if wants_lowest else "DESC"
            wants_single = wants_lowest or any(w in lowered for w in {"highest", "top", "best"})
            direction_word = "ascending" if wants_lowest else "descending"
            return QueryPlan(
                question=question,
                steps=[
                    "Use students, placements, and companies tables.",
                    "Join students to placements on student_id.",
                    "Join placements to companies on company_id.",
                    "Group records by students.branch.",
                    "Calculate AVG(companies.package) as average_package.",
                    f"Sort branches by average_package {direction_word}.",
                ],
                tables=["students", "placements", "companies"],
                filters=filters,
                metrics=["AVG(companies.package) AS average_package"],
                group_by=["students.branch"],
                order_by=[f"average_package {sort_dir}"],
                limit=1 if wants_single else None,
            )

        if "top" in lowered and any(word in lowered for word in {"recruiter", "recruiters", "companies", "company"}):
            filters = [f"placements.year = {year}"] if year else []
            limit = _extract_limit(lowered) or 10
            return QueryPlan(
                question=question,
                steps=[
                    "Use companies and placements tables.",
                    "Join placements to companies on company_id.",
                    "Count placements per company.",
                    "Sort companies by hire_count descending.",
                    f"Return the top {limit} companies.",
                ],
                tables=["placements", "companies"],
                filters=filters,
                metrics=["COUNT(*) AS hire_count"],
                group_by=["companies.company_name"],
                order_by=["hire_count DESC"],
                limit=limit,
            )

        if _asks_for_companies_in_placements(lowered):
            filters = [f"placements.year = {year}"] if year else []
            return QueryPlan(
                question=question,
                steps=[
                    "Use placements and companies tables.",
                    "Join placements to companies on company_id.",
                    "Group by company_name and package.",
                    "Count placement records as placement_count.",
                    "Sort by company_name.",
                ],
                tables=["placements", "companies"],
                filters=filters,
                metrics=["companies.company_name", "companies.package", "COUNT(placements.placement_id) AS placement_count"],
                group_by=["companies.company_name", "companies.package"],
                order_by=["companies.company_name ASC"],
                limit=None,
            )

        # ------------------------------------------------------------------
        # Deterministic spotify-schema plans
        # ------------------------------------------------------------------

        if _is_spotify_genre_query(lowered):
            limit = _extract_limit(lowered) or 5
            return QueryPlan(
                question=question,
                steps=[
                    "Use tracks and genres tables.",
                    "Join tracks to genres on genre_id.",
                    "Group by genres.genre_name.",
                    "Calculate average popularity.",
                    "Sort by average popularity descending.",
                    f"Return the top {limit} genres.",
                ],
                tables=["tracks", "genres"],
                metrics=["genres.genre_name", "ROUND(AVG(tracks.popularity), 2) AS avg_popularity"],
                group_by=["genres.genre_name"],
                order_by=["avg_popularity DESC"],
                limit=limit,
            )

        if _is_spotify_artist_query(lowered):
            limit = _extract_limit(lowered) or 5
            return QueryPlan(
                question=question,
                steps=[
                    "Use tracks and artists tables.",
                    "Join tracks to artists on artist_id.",
                    "Group by artists.artist_name.",
                    "Count tracks.",
                    "Sort by track count descending.",
                    f"Return the top {limit} artists.",
                ],
                tables=["tracks", "artists"],
                metrics=["artists.artist_name", "COUNT(tracks.track_id) AS track_count"],
                group_by=["artists.artist_name"],
                order_by=["track_count DESC"],
                limit=limit,
            )

        if _is_spotify_track_query(lowered):
            limit = _extract_limit(lowered) or 10
            return QueryPlan(
                question=question,
                steps=[
                    "Use tracks table.",
                    "Select track_name, popularity, danceability, and energy.",
                    "Sort by popularity descending.",
                    f"Return the top {limit} tracks.",
                ],
                tables=["tracks"],
                metrics=["tracks.track_name", "tracks.popularity", "tracks.danceability", "tracks.energy"],
                order_by=["tracks.popularity DESC"],
                limit=limit,
            )


        if "cgpa" in lowered and "package" in lowered:
            cgpa = _extract_threshold(lowered, "cgpa") or 8
            package = _extract_package_threshold(lowered) or 10
            return QueryPlan(
                question=question,
                steps=[
                    "Use students, placements, and companies tables.",
                    "Join students to placements and companies.",
                    f"Filter students with CGPA above {cgpa}.",
                    f"Filter companies with package above {package}.",
                    "Return student, branch, CGPA, company, package, and year.",
                ],
                tables=["students", "placements", "companies"],
                filters=[f"students.cgpa > {cgpa}", f"companies.package > {package}"],
                metrics=["students.name", "students.branch", "students.cgpa", "companies.company_name", "companies.package", "placements.year"],
                order_by=["companies.package DESC"],
            )

        if "hired most" in lowered or "most students" in lowered:
            return QueryPlan(
                question=question,
                steps=[
                    "Use companies and placements tables.",
                    "Join placements to companies.",
                    "Count hired students per company.",
                    "Sort by hire_count descending.",
                ],
                tables=["placements", "companies"],
                metrics=["COUNT(*) AS hire_count"],
                group_by=["companies.company_name"],
                order_by=["hire_count DESC"],
                limit=1,
            )

        if "compare" in lowered and "cse" in lowered and "ece" in lowered:
            return QueryPlan(
                question=question,
                steps=[
                    "Use students and placements tables.",
                    "Join students to placements.",
                    "Filter branches CSE and ECE.",
                    "Count placements per branch.",
                    "Sort by branch.",
                ],
                tables=["students", "placements"],
                filters=["students.branch IN ('CSE', 'ECE')"],
                metrics=["COUNT(*) AS placement_count"],
                group_by=["students.branch"],
                order_by=["students.branch ASC"],
            )

        return None


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _extract_year(text: str) -> int | None:
    match = re.search(r"\b(20\d{2})\b", text)
    return int(match.group(1)) if match else None


def _extract_branch(text: str) -> str | None:
    match = re.search(r"\b(cse|ece|it|me)\b", text)
    return match.group(1).upper() if match else None


def _extract_limit(text: str) -> int | None:
    match = re.search(r"\btop\s+(\d+)\b", text)
    return int(match.group(1)) if match else None


def _extract_threshold(text: str, metric: str) -> float | None:
    match = re.search(rf"{metric}\s+(?:above|greater than|over)\s+(\d+(?:\.\d+)?)", text)
    return float(match.group(1)) if match else None


def _extract_package_threshold(text: str) -> float | None:
    match = re.search(r"package\s+(?:above|greater than|over)\s+(\d+(?:\.\d+)?)", text)
    return float(match.group(1)) if match else None


def _asks_for_companies_in_placements(text: str) -> bool:
    company_terms = {"company", "companies", "recruiter", "recruiters"}
    placement_terms = {"placement", "placements", "placed", "hired", "hiring"}
    listing_terms = {"what", "which", "list", "show", "all", "names", "name"}
    has_company = any(term in text for term in company_terms)
    has_placement = any(term in text for term in placement_terms)
    has_listing = any(term in text for term in listing_terms)
    return has_company and has_placement and has_listing


def _is_placement_branch_query(text: str) -> bool:
    """Detect queries about placement performance by branch.

    Matches both formal and casual phrasings:
    - "Which branch had the highest average placement package?"
    - "lowest placement branch"
    - "best branch for placements"
    - "average package by branch"
    """
    # Formal: all three keywords present.
    if "average" in text and "package" in text and "branch" in text:
        return True

    # Casual: branch + placement context + direction word.
    has_branch = "branch" in text
    has_placement = any(w in text for w in {"placement", "placements", "placed", "package", "company", "companies", "recruiter", "recruiters", "hired", "hiring"})
    has_direction = any(w in text for w in {
        "highest", "lowest", "best", "worst", "top", "bottom",
        "maximum", "minimum", "most", "least",
    })
    if has_branch and has_placement and has_direction:
        return True

    # "average package by branch" style.
    if "package" in text and "branch" in text:
        return True

    return False



def _is_spotify_genre_query(text: str) -> bool:
    has_genre = "genre" in text
    has_popularity = any(w in text for w in {"popular", "popularity", "top", "best"})
    return has_genre and has_popularity


def _is_spotify_artist_query(text: str) -> bool:
    has_artist = "artist" in text
    has_count = any(w in text for w in {"most tracks", "track count", "most", "top"})
    return has_artist and has_count


def _is_spotify_track_query(text: str) -> bool:
    has_track = any(w in text for w in {"track", "song", "music"})
    has_metric = any(w in text for w in {"popular", "popularity", "danceability", "energy", "tempo", "longest", "top", "best"})
    return has_track and has_metric


def _parse_json(text: str) -> dict | None:
    """Extract a JSON object from LLM output, handling markdown fences."""
    text = text.strip()
    # Remove markdown fences.
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        # Try to find first { ... } block.
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except (json.JSONDecodeError, ValueError):
                pass
    return None
