import sqlalchemy
from pathlib import Path

engine = sqlalchemy.create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql")

with engine.begin() as conn:
    # Placements schema
    schema_sql = Path("database/schema.sql").read_text()
    for statement in schema_sql.split(";"):
        if statement.strip():
            conn.execute(sqlalchemy.text(statement))

    # Spotify schema
    spotify_sql = Path("database/spotify_schema.sql").read_text()
    for statement in spotify_sql.split(";"):
        if statement.strip():
            conn.execute(sqlalchemy.text(statement))

print("Schemas initialized successfully.")
