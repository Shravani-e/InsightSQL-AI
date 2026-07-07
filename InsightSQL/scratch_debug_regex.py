import re

class ColumnInfo:
    def __init__(self, name):
        self.name = name

class TableInfo:
    def __init__(self, name, columns):
        self.name = name
        self.columns = columns

def find_closing_paren(s: str, open_idx: int) -> int:
    depth = 1
    for i in range(open_idx + 1, len(s)):
        if s[i] == '(':
            depth += 1
        elif s[i] == ')':
            depth -= 1
            if depth == 0:
                return i
    return len(s)

def _has_non_aggregated_columns(select_part: str, schema_metadata: dict) -> bool:
    # Get all valid columns in schema
    all_columns = set()
    table_columns = {}
    for table_name, info in schema_metadata.items():
        table_columns[table_name] = {col.name for col in info.columns}
        all_columns.update(table_columns[table_name])

    # Find all aggregation function open parentheses positions
    # Find all occurrences of avg(, sum(, count(, min(, max( (case insensitive)
    agg_pat = re.compile(r"\b(avg|sum|count|min|max)\s*\(", re.IGNORECASE)
    agg_ranges = []
    for match in agg_pat.finditer(select_part):
        start_idx = match.start()
        # Find the open paren index
        open_paren_idx = select_part.find("(", start_idx)
        close_paren_idx = find_closing_paren(select_part, open_paren_idx)
        agg_ranges.append((open_paren_idx, close_paren_idx))

    # Find all potential column references in select_part.
    # A column reference can be table.column or just column name.
    # e.g., genres.genre_name, tracks.popularity, genre_name, popularity
    word_pat = re.compile(r"\b([a-z_][a-z0-9_]*)(?:\.([a-z_][a-z0-9_]*))?\b", re.IGNORECASE)
    
    for match in word_pat.finditer(select_part):
        word_start = match.start()
        word_end = match.end()
        part1, part2 = match.groups()
        
        # Check if this word is a valid column reference
        is_col = False
        if part2: # table.column
            table_name = part1.lower()
            col_name = part2.lower()
            if table_name in table_columns and col_name in table_columns[table_name]:
                is_col = True
        else: # just column
            col_name = part1.lower()
            # To avoid matching functions like 'round', 'coalesce', 'avg', check if it is in schema columns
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
            # Found a column reference outside any aggregation!
            print(f"Found non-aggregated column reference: {select_part[word_start:word_end]} at index {word_start}")
            return True
            
    return False

# Test cases
schema = {
    "tracks": TableInfo("tracks", [ColumnInfo("popularity"), ColumnInfo("danceability")]),
    "genres": TableInfo("genres", [ColumnInfo("genre_name")])
}

tests = [
    ("select avg(tracks.popularity) as avg_popularity from tracks", False),
    ("select round(avg(tracks.popularity), 2) as avg_popularity from tracks", False),
    ("select genres.genre_name, avg(tracks.popularity) as avg_popularity from tracks", True),
    ("select avg(tracks.popularity) + avg(tracks.danceability) from tracks", False),
    ("select coalesce(avg(tracks.popularity), 0) from tracks", False)
]

for sql, expected in tests:
    select_match = re.match(r"select\s+(.*?)\s+from\s+", sql, re.IGNORECASE)
    select_part = select_match.group(1)
    res = _has_non_aggregated_columns(select_part, schema)
    print(f"SQL: {sql} => Got: {res}, Expected: {expected}")
    assert res == expected
