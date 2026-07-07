"""Database helpers for SQLAlchemy metadata inspection and query execution."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pandas as pd
from sqlalchemy import MetaData, create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from .config import settings


@dataclass(frozen=True)
class ColumnInfo:
    """Metadata for one database column."""

    name: str
    type: str
    nullable: bool
    primary_key: bool = False


@dataclass(frozen=True)
class TableInfo:
    """Metadata for one database table."""

    name: str
    columns: list[ColumnInfo]
    foreign_keys: list[dict[str, Any]]


class DatabaseClient:
    """Small SQLAlchemy wrapper used by agents and the Streamlit interface."""

    def __init__(self, database_url: str | None = None) -> None:
        self.database_url = database_url or settings.database_url
        self.engine: Engine = create_engine(self.database_url, pool_pre_ping=True)

    def get_schema_metadata(self) -> dict[str, TableInfo]:
        """Inspect the connected PostgreSQL database and return table metadata."""
        inspector = inspect(self.engine)
        schema: dict[str, TableInfo] = {}
        for table_name in inspector.get_table_names():
            pk_columns = set(inspector.get_pk_constraint(table_name).get("constrained_columns", []))
            columns = [
                ColumnInfo(
                    name=column["name"],
                    type=str(column["type"]),
                    nullable=bool(column.get("nullable", True)),
                    primary_key=column["name"] in pk_columns,
                )
                for column in inspector.get_columns(table_name)
            ]
            schema[table_name] = TableInfo(
                name=table_name,
                columns=columns,
                foreign_keys=inspector.get_foreign_keys(table_name),
            )
        return schema

    def execute_query(self, sql: str, parameters: Mapping[str, Any] | None = None) -> pd.DataFrame:
        """Execute a read-only SQL statement and return a DataFrame."""
        if not sql.strip().lower().startswith("select"):
            raise ValueError("Only SELECT statements are allowed.")
        try:
            with self.engine.connect() as connection:
                return pd.read_sql_query(text(sql), connection, params=parameters or {})
        except SQLAlchemyError as exc:
            raise RuntimeError(f"Database execution failed: {exc}") from exc

    def read_table(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """Return a preview of a known table for UI comparison."""
        schema = self.get_schema_metadata()
        if table_name not in schema:
            raise ValueError(f"Unknown table: {table_name}")
        safe_limit = max(1, min(limit, 1000))
        with self.engine.connect() as connection:
            return pd.read_sql_query(
                text(f'SELECT * FROM "{table_name}" LIMIT :limit'),
                connection,
                params={"limit": safe_limit},
            )

    def create_schema(self, schema_sql: str, sample_data_sql: str | None = None) -> None:
        """Apply schema and optional sample data SQL scripts."""
        metadata = MetaData()
        metadata.bind = self.engine
        with self.engine.begin() as connection:
            for statement in _split_sql(schema_sql):
                connection.execute(text(statement))
            if sample_data_sql:
                for statement in _split_sql(sample_data_sql):
                    connection.execute(text(statement))


def _split_sql(sql_script: str) -> list[str]:
    return [statement.strip() for statement in sql_script.split(";") if statement.strip()]
