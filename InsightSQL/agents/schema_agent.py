"""Schema agent for selecting relevant database metadata."""

from __future__ import annotations

from utils.db import ColumnInfo, TableInfo


class SchemaAgent:
    """Reads schema metadata and narrows it to tables relevant to a question.

    Works dynamically with *any* PostgreSQL database schema, not just
    placement-related tables.  If keyword-matching fails to identify relevant
    tables, the full schema is returned so downstream Gemini calls can still
    generate correct SQL.
    """

    # Hard-coded hints for the built-in placement schema — kept for backward
    # compatibility so deterministic fallbacks still work without Gemini.
    _PLACEMENT_KEYWORDS: dict[str, set[str]] = {
        "students": {"student", "students", "branch", "cgpa", "skill", "skills", "cse", "ece"},
        "companies": {"company", "companies", "recruiter", "recruiters", "package", "salary"},
        "placements": {"placement", "placements", "hired", "hiring", "year", "2024", "2025"},
    }

    # Hints for the Spotify tracks schema.
    _SPOTIFY_KEYWORDS: dict[str, set[str]] = {
        "tracks": {
            "track", "tracks", "song", "songs", "music", "listen", "duration",
            "danceability", "energy", "tempo", "loudness", "valence",
            "speechiness", "acousticness", "instrumentalness", "liveness",
            "explicit", "popularity", "album",
        },
        "artists": {"artist", "artists", "singer", "singers", "band", "bands", "musician"},
        "genres": {"genre", "genres", "acoustic", "pop", "rock", "jazz", "hip-hop", "classical"},
    }

    def __init__(self, schema_metadata: dict[str, TableInfo]) -> None:
        self.schema_metadata = schema_metadata

    def run(self, question: str) -> dict[str, TableInfo]:
        """Return relevant table metadata for the natural-language question."""
        lowered = question.lower()
        relevant: set[str] = set()

        # Merge built-in keyword maps.
        all_keywords: dict[str, set[str]] = {}
        all_keywords.update(self._PLACEMENT_KEYWORDS)
        all_keywords.update(self._SPOTIFY_KEYWORDS)

        # Auto-generate keywords from real schema table names and column names.
        for table_name, table_info in self.schema_metadata.items():
            auto_kw = {table_name.lower(), table_name.rstrip("s").lower()}
            for col in table_info.columns:
                auto_kw.add(col.name.lower())
            existing = all_keywords.get(table_name, set())
            all_keywords[table_name] = existing | auto_kw

        # Score tables by keyword hits.
        for table, keywords in all_keywords.items():
            if table in self.schema_metadata and any(keyword in lowered for keyword in keywords):
                relevant.add(table)

        # Placement-specific expansion: if any "placement" keyword hit, pull in
        # all three placement tables for proper joins.
        placement_trigger = {"package", "hired", "placement", "recruiter", "company"}
        if any(word in lowered for word in placement_trigger):
            for t in ("students", "companies", "placements"):
                if t in self.schema_metadata:
                    relevant.add(t)

        # Spotify-specific expansion: if track or artist hit, include linked tables.
        spotify_trigger = {"track", "song", "music", "artist", "genre", "album", "popularity"}
        if any(word in lowered for word in spotify_trigger):
            for t in ("tracks", "artists", "genres"):
                if t in self.schema_metadata:
                    relevant.add(t)

        # If nothing matched, return the full schema so Gemini can figure it out.
        if not relevant:
            relevant = set(self.schema_metadata)

        return {table: self.schema_metadata[table] for table in sorted(relevant) if table in self.schema_metadata}

    @staticmethod
    def format_schema(schema: dict[str, TableInfo]) -> str:
        """Format schema metadata for LLM prompts."""
        lines: list[str] = []
        for table_name, table_info in schema.items():
            columns = ", ".join(_format_column(column) for column in table_info.columns)
            lines.append(f"{table_name}({columns})")
        return "\n".join(lines)


def _format_column(column: ColumnInfo) -> str:
    suffix = " primary key" if column.primary_key else ""
    return f"{column.name} {column.type}{suffix}"
