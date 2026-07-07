"""SQL generation agent with Gemini support and deterministic fallbacks."""

from __future__ import annotations

import json
import logging
from typing import Protocol

from .models import QueryPlan

logger = logging.getLogger(__name__)


class GenerativeModel(Protocol):
    """Minimal protocol for an LLM client."""

    def generate_content(self, prompt: str) -> object:
        ...


class SQLGenerationAgent:
    """Converts a structured query plan into PostgreSQL SQL.

    Strategy:
    1. If the question matches a known placement-schema pattern → use
       the deterministic fallback (always correct, no API needed).
    2. If a Gemini model is available → ask Gemini for SQL.
    3. If Gemini fails or is absent → build SQL mechanically from the plan's
       metrics/tables/filters/group_by/order_by fields.
    """

    def __init__(self, model: GenerativeModel | None = None) -> None:
        self.model = model

    def run(self, plan: QueryPlan, schema_context: str) -> str:
        """Generate SQL using the best available strategy."""
        lowered = plan.question.lower()

        # 1. Deterministic fast-path for known placement patterns.
        if _has_deterministic_intent(lowered):
            return self._fallback_sql(plan)

        # 2. Gemini-powered generation for everything else.
        if self.model is not None:
            sql = self._gemini_sql(plan, schema_context)
            if sql:
                logger.info("Gemini generated SQL: %s", sql)
                return sql

        # 3. Mechanical build from plan fields.
        if plan.metrics and plan.tables:
            return _build_sql_from_plan(plan)

        # 4. Last resort — select from first table.
        if plan.tables:
            return f"SELECT * FROM {plan.tables[0]} LIMIT 20"
        return "SELECT 1 AS result"

    # ------------------------------------------------------------------
    # Gemini SQL generation
    # ------------------------------------------------------------------

    def _gemini_sql(self, plan: QueryPlan, schema_context: str) -> str | None:
        """Ask Gemini to generate a PostgreSQL SELECT query."""
        prompt = (
            "You are a PostgreSQL expert. Generate exactly ONE PostgreSQL SELECT query "
            "that answers the question below. Rules:\n"
            "- Use ONLY the tables and columns listed in the schema.\n"
            "- Never hallucinate tables or columns.\n"
            "- Use explicit JOIN conditions.\n"
            "- Do NOT include markdown, comments, DDL, DML, or explanations.\n"
            "- Return ONLY the raw SQL query (no ```sql fences).\n"
            "- Do NOT end with a semicolon.\n\n"
            f"Schema:\n{schema_context}\n\n"
            f"Question: {plan.question}\n\n"
            f"Plan:\n{json.dumps(plan.to_dict(), indent=2)}"
        )
        try:
            response = self.model.generate_content(prompt)
            text = getattr(response, "text", "") or ""
            sql = _clean_sql(text)
            if sql and sql.upper().startswith("SELECT"):
                return sql
            logger.warning("Gemini returned non-SELECT SQL: %s", text[:200])
        except Exception as exc:
            if "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc) or "API_KEY" in str(exc) or "quota" in str(exc).lower():
                raise
            logger.warning("Gemini SQL generation failed: %s", exc)
        return None

    # ------------------------------------------------------------------
    # Deterministic fallback SQL (placement schema)
    # ------------------------------------------------------------------

    def _fallback_sql(self, plan: QueryPlan) -> str:
        question = plan.question.lower()
        if _is_placement_branch_query(question):
            where = _where_clause(plan.filters)
            limit = _limit_clause(plan.limit)
            sort_dir = "ASC" if any(w in question for w in {"lowest", "minimum", "least", "worst", "bottom"}) else "DESC"
            return (
                "SELECT students.branch, ROUND(AVG(companies.package), 2) AS average_package "
                "FROM students "
                "JOIN placements ON students.student_id = placements.student_id "
                "JOIN companies ON placements.company_id = companies.company_id "
                f"{where} "
                "GROUP BY students.branch "
                f"ORDER BY average_package {sort_dir} "
                f"{limit}"
            ).strip()

        if "top" in question and any(word in question for word in {"recruiter", "recruiters", "companies", "company"}):
            where = _where_clause(plan.filters)
            return (
                "SELECT companies.company_name, COUNT(*) AS hire_count "
                "FROM placements "
                "JOIN companies ON placements.company_id = companies.company_id "
                f"{where} "
                "GROUP BY companies.company_name "
                "ORDER BY hire_count DESC "
                f"{_limit_clause(plan.limit)}"
            ).strip()

        if _asks_for_companies_in_placements(question):
            where = _where_clause(plan.filters)
            return (
                "SELECT companies.company_name, companies.package, "
                "COUNT(placements.placement_id) AS placement_count "
                "FROM placements "
                "JOIN companies ON placements.company_id = companies.company_id "
                f"{where} "
                "GROUP BY companies.company_name, companies.package "
                "ORDER BY companies.company_name ASC"
            ).strip()

        if "cgpa" in question and "package" in question:
            where = _where_clause(plan.filters)
            return (
                "SELECT students.name, students.branch, students.cgpa, companies.company_name, "
                "companies.package, placements.year "
                "FROM students "
                "JOIN placements ON students.student_id = placements.student_id "
                "JOIN companies ON placements.company_id = companies.company_id "
                f"{where} "
                "ORDER BY companies.package DESC"
            ).strip()

        # ------------------------------------------------------------------
        # Deterministic fallback SQL (spotify schema)
        # ------------------------------------------------------------------

        if _is_spotify_genre_query(question):
            return (
                "SELECT genres.genre_name, ROUND(AVG(tracks.popularity), 2) AS avg_popularity "
                "FROM tracks "
                "JOIN genres ON tracks.genre_id = genres.genre_id "
                "GROUP BY genres.genre_name "
                "ORDER BY avg_popularity DESC "
                f"{_limit_clause(plan.limit)}"
            ).strip()

        if _is_spotify_artist_query(question):
            return (
                "SELECT artists.artist_name, COUNT(tracks.track_id) AS track_count "
                "FROM tracks "
                "JOIN artists ON tracks.artist_id = artists.artist_id "
                "GROUP BY artists.artist_name "
                "ORDER BY track_count DESC "
                f"{_limit_clause(plan.limit)}"
            ).strip()

        if _is_spotify_track_query(question):
            return (
                "SELECT track_name, popularity, danceability, energy "
                "FROM tracks "
                "ORDER BY popularity DESC "
                f"{_limit_clause(plan.limit)}"
            ).strip()


        if "hired most" in question or "most students" in question:
            return (
                "SELECT companies.company_name, COUNT(*) AS hire_count "
                "FROM placements "
                "JOIN companies ON placements.company_id = companies.company_id "
                "GROUP BY companies.company_name "
                "ORDER BY hire_count DESC "
                "LIMIT 1"
            )

        if "compare" in question and "cse" in question and "ece" in question:
            return (
                "SELECT students.branch, COUNT(*) AS placement_count "
                "FROM students "
                "JOIN placements ON students.student_id = placements.student_id "
                "WHERE students.branch IN ('CSE', 'ECE') "
                "GROUP BY students.branch "
                "ORDER BY students.branch ASC"
            )

        if plan.metrics and plan.tables:
            return _build_sql_from_plan(plan)

        if "students" in plan.tables:
            return "SELECT * FROM students LIMIT 20"
        if plan.tables:
            table_name = plan.tables[0]
            return f"SELECT * FROM {table_name} LIMIT 20"
        return "SELECT 1 AS result"


def create_gemini_model(api_key: str | None, model_name: str) -> GenerativeModel | None:
    """Create a model based on LLM_PROVIDER setting.

    Supports 'gemini' (Google GenAI) and 'deepseek' (OpenAI-compatible API).
    """
    from utils.config import settings

    provider = settings.llm_provider

    if provider == "deepseek":
        if settings.deepseek_api_key:
            logger.info("Using DeepSeek model: %s", settings.deepseek_model)
            return _DeepSeekModel(
                api_key=settings.deepseek_api_key,
                api_url=settings.deepseek_api_url,
                model_name=settings.deepseek_model,
            )
        logger.warning("LLM_PROVIDER=deepseek but DEEPSEEK_API_KEY is not set. Falling back to Gemini.")

    # Default: Gemini
    if not api_key:
        return None
    try:
        from google import genai

        return _GoogleGenAIModel(api_key=api_key, model_name=model_name)
    except Exception:
        pass

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        return _LegacyGoogleGenAIModel(genai.GenerativeModel(model_name))
    except Exception:
        return None


class _GeminiResponseWrapper:
    """Wrapper to mimic the Gemini response object while exposing token attributes."""

    def __init__(self, response: object, prompt_tokens: int = 0, completion_tokens: int = 0) -> None:
        self._response = response
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens

    @property
    def text(self) -> str:
        return getattr(self._response, "text", "")


class _LegacyGoogleGenAIModel:
    """Wrapper for the legacy google.generativeai GenerativeModel to track token usage."""

    def __init__(self, model: object) -> None:
        self.model = model
        self.input_tokens = 0
        self.output_tokens = 0

    def generate_content(self, prompt: str) -> object:
        res = self.model.generate_content(prompt)
        prompt_tokens = 0
        completion_tokens = 0
        if hasattr(res, "usage_metadata") and res.usage_metadata:
            prompt_tokens = getattr(res.usage_metadata, "prompt_token_count", 0) or 0
            completion_tokens = getattr(res.usage_metadata, "candidates_token_count", 0) or 0
        self.input_tokens += prompt_tokens
        self.output_tokens += completion_tokens
        return _GeminiResponseWrapper(res, prompt_tokens, completion_tokens)


class _DeepSeekModel:
    """Adapter for OpenAI-compatible APIs (DeepSeek, etc.).

    Exposes the same .generate_content(prompt) interface used by all agents
    so it is a drop-in replacement for the Gemini model wrapper.
    Uses the ``requests`` library because Cloudflare blocks raw urllib.
    """

    MAX_RETRIES = 3
    MAX_WAIT_SECONDS = 60

    def __init__(self, api_key: str, api_url: str, model_name: str) -> None:
        self.api_key = api_key
        self.api_url = api_url
        self.model_name = model_name
        self.input_tokens = 0
        self.output_tokens = 0

    def generate_content(self, prompt: str) -> object:
        """Call the OpenAI-compatible chat completions endpoint."""
        import time
        import requests

        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 4096,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "InsightSQL/1.0",
        }

        last_exc: Exception | None = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                resp = requests.post(
                    self.api_url, json=payload, headers=headers, timeout=120,
                )
                if resp.status_code == 429:
                    wait = min(30 * attempt, self.MAX_WAIT_SECONDS)
                    if attempt < self.MAX_RETRIES:
                        logger.info(
                            "DeepSeek rate-limited (attempt %d/%d). Waiting %ds...",
                            attempt, self.MAX_RETRIES, wait,
                        )
                        time.sleep(wait)
                        continue
                    resp.raise_for_status()

                resp.raise_for_status()
                body = resp.json()
                msg = body["choices"][0]["message"]
                # DeepSeek puts thinking in reasoning_content; answer in content.
                text = msg.get("content") or msg.get("reasoning_content") or ""
                
                # Extract usage
                usage = body.get("usage", {})
                prompt_tokens = usage.get("prompt_tokens", 0) or 0
                completion_tokens = usage.get("completion_tokens", 0) or 0
                
                self.input_tokens += prompt_tokens
                self.output_tokens += completion_tokens
                
                return _DeepSeekResponse(text, prompt_tokens, completion_tokens)
            except Exception as exc:
                last_exc = exc
                exc_str = str(exc)
                if "429" in exc_str or "rate" in exc_str.lower():
                    wait = min(30 * attempt, self.MAX_WAIT_SECONDS)
                    if attempt < self.MAX_RETRIES:
                        logger.info(
                            "DeepSeek rate-limited (attempt %d/%d). Waiting %ds...",
                            attempt, self.MAX_RETRIES, wait,
                        )
                        time.sleep(wait)
                        continue
                raise

        raise last_exc  # type: ignore[misc]


class _DeepSeekResponse:
    """Mimics the Gemini response object so agents can use response.text."""

    def __init__(self, text: str, prompt_tokens: int = 0, completion_tokens: int = 0) -> None:
        self.text = text
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens


class _GoogleGenAIModel:
    """Adapter for Google's google-genai SDK with automatic retry on rate limits.

    When the free-tier quota is exhausted (429 RESOURCE_EXHAUSTED), the model
    parses the retry delay from the error and waits before retrying.  This
    ensures that *all* agents (planner, SQL, insight, correction, recommendation)
    automatically handle rate limits without falling back to bad deterministic SQL.
    """

    MAX_RETRIES = 3
    MAX_WAIT_SECONDS = 90  # Don't wait longer than this per retry.

    def __init__(self, api_key: str, model_name: str) -> None:
        from google import genai

        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.input_tokens = 0
        self.output_tokens = 0

    def generate_content(self, prompt: str) -> object:
        """Call Gemini with automatic retry on 429 rate-limit errors."""
        last_exc: Exception | None = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                res = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                )
                prompt_tokens = 0
                completion_tokens = 0
                if hasattr(res, "usage_metadata") and res.usage_metadata:
                    prompt_tokens = getattr(res.usage_metadata, "prompt_token_count", 0) or 0
                    completion_tokens = getattr(res.usage_metadata, "candidates_token_count", 0) or 0
                self.input_tokens += prompt_tokens
                self.output_tokens += completion_tokens
                return _GeminiResponseWrapper(res, prompt_tokens, completion_tokens)
            except Exception as exc:
                last_exc = exc
                exc_str = str(exc)

                # Only retry on rate-limit (429) errors.
                if "429" not in exc_str and "RESOURCE_EXHAUSTED" not in exc_str:
                    raise

                # Parse wait time from error message.
                wait = _parse_retry_delay(exc_str)
                if wait > self.MAX_WAIT_SECONDS:
                    wait = self.MAX_WAIT_SECONDS

                if attempt < self.MAX_RETRIES:
                    logger.info(
                        "Gemini rate-limited (attempt %d/%d). Waiting %.0fs before retry...",
                        attempt, self.MAX_RETRIES, wait,
                    )
                    import time
                    time.sleep(wait)
                else:
                    logger.warning(
                        "Gemini rate-limited after %d attempts. Last wait would be %.0fs.",
                        self.MAX_RETRIES, wait,
                    )
                    raise

        raise last_exc  # Should never reach here, but just in case.


def _parse_retry_delay(error_text: str) -> float:
    """Extract the retry delay (in seconds) from a Gemini 429 error message.

    Looks for patterns like:
    - 'retryDelay': '52s'
    - 'Please retry in 52.746455746s'
    - Falls back to 60s if not found.
    """
    import re

    # Pattern 1: retryDelay field in JSON.
    match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', error_text)
    if match:
        return float(match.group(1))

    # Pattern 2: "Please retry in Xs" text.
    match = re.search(r"retry in (\d+(?:\.\d+)?)s", error_text, re.IGNORECASE)
    if match:
        return float(match.group(1))

    # Default: wait 60 seconds.
    return 60.0



def _clean_sql(text: str) -> str:
    text = text.replace("```sql", "").replace("```", "").strip().rstrip(";")
    # Remove leading/trailing whitespace lines.
    lines = [line for line in text.split("\n") if line.strip()]
    return "\n".join(lines)


def _where_clause(filters: list[str]) -> str:
    return f"WHERE {' AND '.join(filters)}" if filters else ""


def _limit_clause(limit: int | None) -> str:
    return f"LIMIT {limit}" if limit else ""


def _asks_for_companies_in_placements(text: str) -> bool:
    company_terms = {"company", "companies", "recruiter", "recruiters"}
    placement_terms = {"placement", "placements", "placed", "hired", "hiring"}
    listing_terms = {"what", "which", "list", "show", "all", "names", "name"}
    return (
        any(term in text for term in company_terms)
        and any(term in text for term in placement_terms)
        and any(term in text for term in listing_terms)
    )


def _is_placement_branch_query(text: str) -> bool:
    """Detect queries about placement performance by branch."""
    if "average" in text and "package" in text and "branch" in text:
        return True
    has_branch = "branch" in text
    has_placement = any(w in text for w in {"placement", "placements", "placed", "package", "company", "companies", "recruiter", "recruiters", "hired", "hiring"})
    has_direction = any(w in text for w in {
        "highest", "lowest", "best", "worst", "top", "bottom",
        "maximum", "minimum", "most", "least",
    })
    if has_branch and has_placement and has_direction:
        return True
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


def _has_deterministic_intent(text: str) -> bool:
    return (
        _is_placement_branch_query(text)
        or ("top" in text and any(word in text for word in {"recruiter", "recruiters", "companies", "company"}))
        or _asks_for_companies_in_placements(text)
        or ("cgpa" in text and "package" in text)
        or ("hired most" in text or "most students" in text)
        or ("compare" in text and "cse" in text and "ece" in text)
        or _is_spotify_genre_query(text)
        or _is_spotify_artist_query(text)
        or _is_spotify_track_query(text)
    )


def _build_sql_from_plan(plan: QueryPlan) -> str:
    select_clause = ", ".join(plan.metrics)
    from_clause = _from_clause(plan.tables)
    where = _where_clause(plan.filters)
    group_by = f"GROUP BY {', '.join(plan.group_by)}" if plan.group_by else ""
    order_by = f"ORDER BY {', '.join(plan.order_by)}" if plan.order_by else ""
    limit = _limit_clause(plan.limit)
    return " ".join(
        part
        for part in [f"SELECT {select_clause}", from_clause, where, group_by, order_by, limit]
        if part
    ).strip()


def _from_clause(tables: list[str]) -> str:
    table_set = set(tables)

    # Placement schema joins.
    if table_set == {"students", "placements", "companies"}:
        return (
            "FROM students "
            "JOIN placements ON students.student_id = placements.student_id "
            "JOIN companies ON placements.company_id = companies.company_id"
        )
    if table_set == {"placements", "companies"}:
        return "FROM placements JOIN companies ON placements.company_id = companies.company_id"
    if table_set == {"students", "placements"}:
        return "FROM students JOIN placements ON students.student_id = placements.student_id"

    # Spotify schema joins.
    if table_set == {"tracks", "artists", "genres"}:
        return (
            "FROM tracks "
            "JOIN artists ON tracks.artist_id = artists.artist_id "
            "JOIN genres ON tracks.genre_id = genres.genre_id"
        )
    if table_set == {"tracks", "artists"}:
        return "FROM tracks JOIN artists ON tracks.artist_id = artists.artist_id"
    if table_set == {"tracks", "genres"}:
        return "FROM tracks JOIN genres ON tracks.genre_id = genres.genre_id"

    # Single table.
    if len(tables) == 1:
        return f"FROM {tables[0]}"

    # Unknown join — just list tables (Gemini should handle this).
    return f"FROM {tables[0]}"
