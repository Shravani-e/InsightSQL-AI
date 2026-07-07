"""In-memory sample database used when PostgreSQL is unavailable."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from typing import Any

import pandas as pd

from .db import ColumnInfo, TableInfo


class SampleDatabaseClient:
    """SQLite-backed sample data client for local demos without PostgreSQL."""

    def __init__(self) -> None:
        self.connection = sqlite3.connect(":memory:", check_same_thread=False)
        self._load_sample_data()

    def get_schema_metadata(self) -> dict[str, TableInfo]:
        """Return metadata matching the project PostgreSQL schema."""
        return {
            "students": TableInfo(
                name="students",
                columns=[
                    ColumnInfo("student_id", "INTEGER", False, True),
                    ColumnInfo("name", "VARCHAR", False),
                    ColumnInfo("branch", "VARCHAR", False),
                    ColumnInfo("cgpa", "NUMERIC", False),
                    ColumnInfo("skills", "TEXT", True),
                ],
                foreign_keys=[],
            ),
            "companies": TableInfo(
                name="companies",
                columns=[
                    ColumnInfo("company_id", "INTEGER", False, True),
                    ColumnInfo("company_name", "VARCHAR", False),
                    ColumnInfo("package", "NUMERIC", False),
                ],
                foreign_keys=[],
            ),
            "placements": TableInfo(
                name="placements",
                columns=[
                    ColumnInfo("placement_id", "INTEGER", False, True),
                    ColumnInfo("student_id", "INTEGER", False),
                    ColumnInfo("company_id", "INTEGER", False),
                    ColumnInfo("year", "INTEGER", False),
                ],
                foreign_keys=[],
            ),
            "tracks": TableInfo(
                name="tracks",
                columns=[
                    ColumnInfo("track_id", "VARCHAR", False, True),
                    ColumnInfo("track_name", "VARCHAR", False),
                    ColumnInfo("album_name", "VARCHAR", True),
                    ColumnInfo("artist_id", "INTEGER", False),
                    ColumnInfo("genre_id", "INTEGER", False),
                    ColumnInfo("popularity", "INTEGER", False),
                    ColumnInfo("duration_ms", "INTEGER", True),
                    ColumnInfo("explicit", "BOOLEAN", False),
                    ColumnInfo("danceability", "NUMERIC", True),
                    ColumnInfo("energy", "NUMERIC", True),
                    ColumnInfo("loudness", "NUMERIC", True),
                    ColumnInfo("speechiness", "NUMERIC", True),
                    ColumnInfo("acousticness", "NUMERIC", True),
                    ColumnInfo("instrumentalness", "NUMERIC", True),
                    ColumnInfo("liveness", "NUMERIC", True),
                    ColumnInfo("valence", "NUMERIC", True),
                    ColumnInfo("tempo", "NUMERIC", True),
                    ColumnInfo("time_signature", "INTEGER", True),
                ],
                foreign_keys=[],
            ),
            "artists": TableInfo(
                name="artists",
                columns=[
                    ColumnInfo("artist_id", "INTEGER", False, True),
                    ColumnInfo("artist_name", "VARCHAR", False),
                ],
                foreign_keys=[],
            ),
            "genres": TableInfo(
                name="genres",
                columns=[
                    ColumnInfo("genre_id", "INTEGER", False, True),
                    ColumnInfo("genre_name", "VARCHAR", False),
                ],
                foreign_keys=[],
            ),
        }

    def execute_query(self, sql: str, parameters: Mapping[str, Any] | None = None) -> pd.DataFrame:
        """Execute a read-only SQL statement against the in-memory sample data."""
        if not sql.strip().lower().startswith("select"):
            raise ValueError("Only SELECT statements are allowed.")
        return pd.read_sql_query(sql, self.connection, params=parameters or {})

    def read_table(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """Return a preview of a known sample table for UI comparison."""
        if table_name not in self.get_schema_metadata():
            raise ValueError(f"Unknown table: {table_name}")
        safe_limit = max(1, min(limit, 1000))
        return pd.read_sql_query(
            f'SELECT * FROM "{table_name}" LIMIT ?',
            self.connection,
            params=(safe_limit,),
        )

    def _load_sample_data(self) -> None:
        cursor = self.connection.cursor()
        cursor.executescript(
            """
            CREATE TABLE students (
                student_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                branch TEXT NOT NULL,
                cgpa REAL NOT NULL,
                skills TEXT
            );

            CREATE TABLE companies (
                company_id INTEGER PRIMARY KEY,
                company_name TEXT NOT NULL UNIQUE,
                package REAL NOT NULL
            );

            CREATE TABLE placements (
                placement_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL,
                company_id INTEGER NOT NULL,
                year INTEGER NOT NULL
            );

            CREATE TABLE artists (
                artist_id INTEGER PRIMARY KEY,
                artist_name TEXT NOT NULL
            );

            CREATE TABLE genres (
                genre_id INTEGER PRIMARY KEY,
                genre_name TEXT NOT NULL
            );

            CREATE TABLE tracks (
                track_id TEXT PRIMARY KEY,
                track_name TEXT NOT NULL,
                album_name TEXT,
                artist_id INTEGER NOT NULL,
                genre_id INTEGER NOT NULL,
                popularity INTEGER NOT NULL,
                duration_ms INTEGER,
                explicit BOOLEAN,
                danceability REAL,
                energy REAL,
                loudness REAL,
                speechiness REAL,
                acousticness REAL,
                instrumentalness REAL,
                liveness REAL,
                valence REAL,
                tempo REAL,
                time_signature INTEGER
            );

            INSERT INTO students (student_id, name, branch, cgpa, skills) VALUES
            (1, 'Aarav Sharma', 'CSE', 9.10, 'Python, SQL, ML'),
            (2, 'Diya Mehta', 'CSE', 8.80, 'Java, Spring, DSA'),
            (3, 'Kabir Rao', 'CSE', 8.40, 'Data Engineering, Spark'),
            (4, 'Ananya Iyer', 'ECE', 8.70, 'Embedded Systems, C++'),
            (5, 'Rohan Gupta', 'ECE', 8.20, 'VLSI, Python'),
            (6, 'Meera Nair', 'IT', 8.95, 'Cloud, DevOps, SQL'),
            (7, 'Vivaan Das', 'IT', 8.10, 'React, Node.js'),
            (8, 'Sara Khan', 'ME', 7.90, 'CAD, Analytics'),
            (9, 'Arjun Sen', 'CSE', 9.30, 'AI, NLP, Python'),
            (10, 'Ishita Roy', 'ECE', 8.00, 'IoT, Signals');

            INSERT INTO companies (company_id, company_name, package) VALUES
            (1, 'Google', 42.00),
            (2, 'Microsoft', 38.00),
            (3, 'Amazon', 32.00),
            (4, 'TCS Digital', 12.00),
            (5, 'Infosys', 9.50),
            (6, 'Qualcomm', 28.00),
            (7, 'Deloitte', 14.00);

            INSERT INTO placements (placement_id, student_id, company_id, year) VALUES
            (1, 1, 1, 2025),
            (2, 2, 2, 2025),
            (3, 3, 3, 2025),
            (4, 4, 6, 2025),
            (5, 5, 7, 2025),
            (6, 6, 2, 2025),
            (7, 7, 4, 2025),
            (8, 8, 5, 2025),
            (9, 9, 1, 2024),
            (10, 10, 6, 2024),
            (11, 9, 2, 2025);

            INSERT INTO artists (artist_id, artist_name) VALUES
            (1, 'The Weeknd'),
            (2, 'Taylor Swift'),
            (3, 'Drake'),
            (4, 'Bad Bunny'),
            (5, 'Ed Sheeran');

            INSERT INTO genres (genre_id, genre_name) VALUES
            (1, 'Pop'),
            (2, 'Hip Hop'),
            (3, 'R&B'),
            (4, 'Reggaeton'),
            (5, 'Country');

            INSERT INTO tracks (track_id, track_name, artist_id, genre_id, popularity, danceability, energy) VALUES
            ('1', 'Blinding Lights', 1, 1, 95, 0.514, 0.730),
            ('2', 'Save Your Tears', 1, 1, 92, 0.680, 0.826),
            ('3', 'Starboy', 1, 3, 90, 0.679, 0.587),
            ('4', 'Anti-Hero', 2, 1, 93, 0.637, 0.643),
            ('5', 'Blank Space', 2, 1, 88, 0.760, 0.703),
            ('6', 'Cruel Summer', 2, 1, 96, 0.552, 0.702),
            ('7', 'Gods Plan', 3, 2, 89, 0.754, 0.449),
            ('8', 'One Dance', 3, 2, 87, 0.792, 0.625),
            ('9', 'Tití Me Preguntó', 4, 4, 91, 0.650, 0.715),
            ('10', 'Shape of You', 5, 1, 86, 0.825, 0.652);
            """
        )
        self.connection.commit()
