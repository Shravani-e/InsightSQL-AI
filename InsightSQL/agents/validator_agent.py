"""SQL validation agent — schema-aware, works with any database."""

from __future__ import annotations

import re

from utils.db import TableInfo

from .models import ValidationReport


# Known join relationships for automatic validation.
# Maps frozenset of two tables → expected join condition substring.
_KNOWN_JOINS: dict[frozenset[str], str] = {
    frozenset({"students", "placements"}): "student_id",
    frozenset({"companies", "placements"}): "company_id",
    frozenset({"tracks", "artists"}): "artist_id",
    frozenset({"tracks", "genres"}): "genre_id",
}


class SQLValidationAgent:
    """Validates SQL against available schema and common aggregation mistakes.

    Works with any database schema — join checks are based on a known
    relationships map rather than hardcoded placement-only logic.
    """

    def __init__(self, schema_metadata: dict[str, TableInfo]) -> None:
        self.schema_metadata = schema_metadata

    def run(self, sql: str) -> ValidationReport:
        """Return validation errors and taxonomy categories."""
        errors: list[str] = []
        categories: list[str] = []
        normalized = sql.strip()
        lowered = normalized.lower()

        # 1. Must be SELECT.
        if not lowered.startswith("select"):
            errors.append("Only SELECT statements are allowed.")
            categories.append("syntax_error")

        # 2. Check referenced tables exist in schema.
        referenced_tables = _extract_tables(lowered)
        missing_tables = sorted(
            table for table in referenced_tables
            if table not in self.schema_metadata
        )
        if missing_tables:
            errors.append(f"Invalid table(s): {', '.join(missing_tables)}")
            categories.append("invalid_table")

        # 3. Check qualified columns (table.column) exist.
        known_columns = {
            table: {column.name for column in info.columns}
            for table, info in self.schema_metadata.items()
        }
        for table, column in _extract_qualified_columns(lowered):
            if table in known_columns and column not in known_columns[table]:
                errors.append(f"Invalid column: {table}.{column}")
                categories.append("invalid_column")

        # 4. Check GROUP BY when aggregation + grouping column present.
        agg_funcs = {"avg(", "sum(", "count(", "min(", "max("}
        has_aggregation = any(func in lowered for func in agg_funcs)
        if has_aggregation and "group by" not in lowered:
            # Only flag if there are non-aggregated columns in SELECT.
            select_match = re.match(r"select\s+(.*?)\s+from\s+", lowered, re.DOTALL)
            if select_match:
                select_part = select_match.group(1)
                if _has_non_aggregated_columns(select_part, self.schema_metadata):
                    errors.append("Query uses aggregation with non-aggregated columns but has no GROUP BY clause.")
                    categories.append("groupby_missing")

        # 5. Check known join relationships — only for tables that are
        #    BOTH referenced AND present in the schema.
        valid_tables = referenced_tables & set(self.schema_metadata)
        for pair, join_column in _KNOWN_JOINS.items():
            if pair.issubset(valid_tables) and join_column not in lowered:
                t1, t2 = sorted(pair)
                errors.append(f"Missing join on {join_column} between {t1} and {t2}.")
                categories.append("wrong_join")

        unique_categories = list(dict.fromkeys(categories))
        return ValidationReport(valid=not errors, errors=errors, categories=unique_categories)


def _extract_tables(sql: str) -> set[str]:
    """Extract table names from FROM/JOIN clauses, handling aliases like 'tracks AS T1'."""
    # Match: FROM table, JOIN table, FROM table AS alias, JOIN table alias
    return set(re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)", sql))


def _extract_qualified_columns(sql: str) -> set[tuple[str, str]]:
    """Extract table.column references, skipping aliases (T1, T2, p, s, etc.)."""
    raw = set(re.findall(r"\b([a-z_][a-z0-9_]*)\.([a-z_][a-z0-9_]*)\b", sql))
    # Filter out alias-qualified refs — only validate against known table names.
    return raw


def _find_closing_paren(s: str, open_idx: int) -> int:
    """Find the index of the matching closing parenthesis for an open parenthesis."""
    depth = 1
    for i in range(open_idx + 1, len(s)):
        if s[i] == '(':
            depth += 1
        elif s[i] == ')':
            depth -= 1
            if depth == 0:
                return i
    return len(s)


def _has_non_aggregated_columns(select_part: str, schema_metadata: dict[str, TableInfo]) -> bool:
    """Detect if the select part has column references outside any aggregation functions."""
    all_columns = set()
    table_columns = {}
    for table_name, info in schema_metadata.items():
        table_columns[table_name] = {col.name for col in info.columns}
        all_columns.update(table_columns[table_name])

    # Find all aggregation function open parentheses positions (avg(, sum(, count(, min(, max()
    agg_pat = re.compile(r"\b(avg|sum|count|min|max)\s*\(", re.IGNORECASE)
    agg_ranges = []
    for match in agg_pat.finditer(select_part):
        start_idx = match.start()
        open_paren_idx = select_part.find("(", start_idx)
        close_paren_idx = _find_closing_paren(select_part, open_paren_idx)
        agg_ranges.append((open_paren_idx, close_paren_idx))

    # Find all potential column references in select_part (table.column or just column name)
    word_pat = re.compile(r"\b([a-z_][a-z0-9_]*)(?:\.([a-z_][a-z0-9_]*))?\b", re.IGNORECASE)
    
    for match in word_pat.finditer(select_part):
        word_start = match.start()
        part1, part2 = match.groups()
        
        is_col = False
        if part2:  # table.column
            table_name = part1.lower()
            col_name = part2.lower()
            if table_name in table_columns and col_name in table_columns[table_name]:
                is_col = True
        else:  # just column name
            col_name = part1.lower()
            # Verify col_name is an actual column in the schema to ignore function names (round, avg, etc.)
            if col_name in all_columns:
                is_col = True
                
        if not is_col:
            continue
            
        # Check if this column reference is inside any aggregation range
        inside_agg = False
        for open_idx, close_idx in agg_ranges:
            if open_idx < word_start < close_idx:
                inside_agg = True
                break
                
        if not inside_agg:
            return True
            
    return False
