#!/usr/bin/env python3
"""Load the Spotify Tracks dataset from Hugging Face into PostgreSQL.

Fetches rows from the HF Dataset Viewer API page-by-page and inserts them
into a normalized schema (artists → genres → tracks).

Usage
-----
    python scripts/load_spotify_dataset.py --limit 1000 --replace
    python scripts/load_spotify_dataset.py --limit 5000 --database-url postgresql+psycopg2://user:pass@host/db
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Optional dotenv support
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
HF_ROWS_URL = (
    "https://datasets-server.huggingface.co/rows"
    "?dataset=maharshipandya/spotify-tracks-dataset"
    "&config=default&split=train"
)
PAGE_SIZE = 100
DEFAULT_DB_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql"

SCHEMA_SQL_PATH = Path(__file__).resolve().parent.parent / "database" / "spotify_schema.sql"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fetch_page(offset: int, length: int = PAGE_SIZE) -> list[dict[str, Any]]:
    """Fetch a page of rows from the HF Dataset Viewer API.

    Parameters
    ----------
    offset : int
        Row offset to start fetching from.
    length : int
        Number of rows to fetch (max 100 per API call).

    Returns
    -------
    list[dict[str, Any]]
        A list of row dicts extracted from the ``rows[*].row`` path.
    """
    url = f"{HF_ROWS_URL}&offset={offset}&length={length}"
    retries = 3
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "spotify-loader/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return [r["row"] for r in data.get("rows", [])]
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as exc:
            if attempt == retries:
                print(f"  [ERROR] Failed to fetch offset={offset} after {retries} attempts: {exc}")
                return []
            wait = 2 ** attempt
            print(f"  [WARN] Fetch failed (attempt {attempt}/{retries}), retrying in {wait}s …")
            time.sleep(wait)
    return []


def create_schema(engine: Engine) -> None:
    """Run the SQL schema file to create tables if they don't already exist.

    Parameters
    ----------
    engine : Engine
        SQLAlchemy engine connected to the target database.
    """
    if not SCHEMA_SQL_PATH.exists():
        print(f"[ERROR] Schema file not found: {SCHEMA_SQL_PATH}")
        sys.exit(1)

    ddl = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    with engine.begin() as conn:
        for statement in ddl.split(";"):
            stmt = statement.strip()
            if stmt:
                conn.execute(text(stmt))
    print("[OK] Schema tables created / verified.")


def drop_tables(engine: Engine) -> None:
    """Drop existing Spotify tables so they can be recreated (--replace).

    Parameters
    ----------
    engine : Engine
        SQLAlchemy engine connected to the target database.
    """
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS tracks CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS genres CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS artists CASCADE"))
    print("[OK] Existing tables dropped (--replace).")


# ---------------------------------------------------------------------------
# Core loader
# ---------------------------------------------------------------------------

def upsert_artist(conn: Any, artist_name: str) -> int:
    """Insert an artist (or retrieve existing) and return artist_id.

    Parameters
    ----------
    conn : Any
        Active SQLAlchemy connection (inside a transaction).
    artist_name : str
        The artist's display name.

    Returns
    -------
    int
        The ``artist_id`` primary key.
    """
    result = conn.execute(
        text(
            "INSERT INTO artists (artist_name) VALUES (:name) "
            "ON CONFLICT (artist_name) DO NOTHING "
            "RETURNING artist_id"
        ),
        {"name": artist_name},
    )
    row = result.fetchone()
    if row:
        return row[0]
    # Already exists – look it up
    row = conn.execute(
        text("SELECT artist_id FROM artists WHERE artist_name = :name"),
        {"name": artist_name},
    ).fetchone()
    return row[0]  # type: ignore[index]


def upsert_genre(conn: Any, genre_name: str) -> int:
    """Insert a genre (or retrieve existing) and return genre_id.

    Parameters
    ----------
    conn : Any
        Active SQLAlchemy connection (inside a transaction).
    genre_name : str
        The genre label.

    Returns
    -------
    int
        The ``genre_id`` primary key.
    """
    result = conn.execute(
        text(
            "INSERT INTO genres (genre_name) VALUES (:name) "
            "ON CONFLICT (genre_name) DO NOTHING "
            "RETURNING genre_id"
        ),
        {"name": genre_name},
    )
    row = result.fetchone()
    if row:
        return row[0]
    row = conn.execute(
        text("SELECT genre_id FROM genres WHERE genre_name = :name"),
        {"name": genre_name},
    ).fetchone()
    return row[0]  # type: ignore[index]


def upsert_track(conn: Any, row: dict[str, Any], artist_id: int, genre_id: int, replace: bool) -> None:
    """Insert (or update) a single track row.

    Parameters
    ----------
    conn : Any
        Active SQLAlchemy connection.
    row : dict[str, Any]
        Raw row dict from the HF API.
    artist_id : int
        FK to ``artists.artist_id``.
    genre_id : int
        FK to ``genres.genre_id``.
    replace : bool
        If True, update the row on conflict; otherwise skip.
    """
    params = {
        "track_id": row.get("track_id", ""),
        "track_name": row.get("track_name", ""),
        "album_name": row.get("album_name"),
        "artist_id": artist_id,
        "genre_id": genre_id,
        "popularity": row.get("popularity", 0),
        "duration_ms": row.get("duration_ms"),
        "explicit": row.get("explicit", False),
        "danceability": row.get("danceability"),
        "energy": row.get("energy"),
        "loudness": row.get("loudness"),
        "speechiness": row.get("speechiness"),
        "acousticness": row.get("acousticness"),
        "instrumentalness": row.get("instrumentalness"),
        "liveness": row.get("liveness"),
        "valence": row.get("valence"),
        "tempo": row.get("tempo"),
        "time_signature": row.get("time_signature"),
    }

    if replace:
        sql = text("""
            INSERT INTO tracks (
                track_id, track_name, album_name, artist_id, genre_id,
                popularity, duration_ms, explicit,
                danceability, energy, loudness, speechiness,
                acousticness, instrumentalness, liveness, valence,
                tempo, time_signature
            ) VALUES (
                :track_id, :track_name, :album_name, :artist_id, :genre_id,
                :popularity, :duration_ms, :explicit,
                :danceability, :energy, :loudness, :speechiness,
                :acousticness, :instrumentalness, :liveness, :valence,
                :tempo, :time_signature
            )
            ON CONFLICT (track_id) DO UPDATE SET
                track_name       = EXCLUDED.track_name,
                album_name       = EXCLUDED.album_name,
                artist_id        = EXCLUDED.artist_id,
                genre_id         = EXCLUDED.genre_id,
                popularity       = EXCLUDED.popularity,
                duration_ms      = EXCLUDED.duration_ms,
                explicit         = EXCLUDED.explicit,
                danceability     = EXCLUDED.danceability,
                energy           = EXCLUDED.energy,
                loudness         = EXCLUDED.loudness,
                speechiness      = EXCLUDED.speechiness,
                acousticness     = EXCLUDED.acousticness,
                instrumentalness = EXCLUDED.instrumentalness,
                liveness         = EXCLUDED.liveness,
                valence          = EXCLUDED.valence,
                tempo            = EXCLUDED.tempo,
                time_signature   = EXCLUDED.time_signature
        """)
    else:
        sql = text("""
            INSERT INTO tracks (
                track_id, track_name, album_name, artist_id, genre_id,
                popularity, duration_ms, explicit,
                danceability, energy, loudness, speechiness,
                acousticness, instrumentalness, liveness, valence,
                tempo, time_signature
            ) VALUES (
                :track_id, :track_name, :album_name, :artist_id, :genre_id,
                :popularity, :duration_ms, :explicit,
                :danceability, :energy, :loudness, :speechiness,
                :acousticness, :instrumentalness, :liveness, :valence,
                :tempo, :time_signature
            )
            ON CONFLICT (track_id) DO NOTHING
        """)

    conn.execute(sql, params)


def load_dataset(engine: Engine, limit: int, replace: bool) -> None:
    """Fetch rows from HF and load them into PostgreSQL.

    Parameters
    ----------
    engine : Engine
        SQLAlchemy engine.
    limit : int
        Maximum number of rows to load.
    replace : bool
        Whether to update existing rows on conflict.
    """
    loaded = 0
    offset = 0
    if not replace:
        try:
            with engine.connect() as conn:
                res = conn.execute(text("SELECT COUNT(*) FROM tracks")).fetchone()
                if res:
                    offset = res[0]
                    print(f"[RESUME] Found {offset:,} existing tracks in database. Resuming load from offset={offset}.")
        except Exception:
            pass
    skipped = 0
    artist_cache: dict[str, int] = {}
    genre_cache: dict[str, int] = {}
    start_time = time.time()

    print(f"\n{'='*60}")
    print(f"  Spotify Dataset Loader")
    print(f"  Target rows : {limit}")
    print(f"  Replace mode: {replace}")
    print(f"{'='*60}\n")

    while loaded < limit:
        page_size = min(PAGE_SIZE, limit - loaded)
        rows = fetch_page(offset, page_size)
        if not rows:
            print(f"  No more rows returned at offset={offset}. Stopping.")
            break

        with engine.begin() as conn:
            for row in rows:
                if loaded >= limit:
                    break

                track_id = row.get("track_id", "")
                if not track_id:
                    skipped += 1
                    continue

                # --- Normalize artist ---
                artist_name = (row.get("artists") or "Unknown").strip()
                if artist_name in artist_cache:
                    artist_id = artist_cache[artist_name]
                else:
                    artist_id = upsert_artist(conn, artist_name)
                    artist_cache[artist_name] = artist_id

                # --- Normalize genre ---
                genre_name = (row.get("track_genre") or "Unknown").strip()
                if genre_name in genre_cache:
                    genre_id = genre_cache[genre_name]
                else:
                    genre_id = upsert_genre(conn, genre_name)
                    genre_cache[genre_name] = genre_id

                # --- Insert track ---
                try:
                    upsert_track(conn, row, artist_id, genre_id, replace)
                    loaded += 1
                except Exception as exc:
                    skipped += 1
                    print(f"  [WARN] Skipped track {track_id}: {exc}")

        # Progress report every page
        elapsed = time.time() - start_time
        rate = loaded / elapsed if elapsed > 0 else 0
        print(f"  [PROGRESS] {loaded:,} / {limit:,} rows loaded  "
              f"({rate:.0f} rows/s, {skipped} skipped)")

        offset += page_size

    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"  Done!  {loaded:,} rows loaded in {elapsed:.1f}s")
    print(f"  Unique artists : {len(artist_cache):,}")
    print(f"  Unique genres  : {len(genre_cache):,}")
    print(f"  Skipped rows   : {skipped:,}")
    print(f"{'='*60}\n")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns
    -------
    argparse.Namespace
        Parsed arguments with ``limit``, ``replace``, and ``database_url``.
    """
    parser = argparse.ArgumentParser(
        description="Load the Spotify Tracks dataset from Hugging Face into PostgreSQL.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=1000,
        help="Maximum number of rows to load (default: 1000).",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        default=False,
        help="If set, update existing rows on conflict instead of skipping.",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=None,
        help=(
            "SQLAlchemy database URL. "
            "Falls back to DATABASE_URL env var, then to the built-in default."
        ),
    )
    return parser.parse_args()


def main() -> None:
    """Entry-point: parse args, connect to DB, create schema, and load data."""
    args = parse_args()

    db_url: str = (
        args.database_url
        or os.environ.get("DATABASE_URL")
        or DEFAULT_DB_URL
    )
    print(f"[DB] Connecting to: {db_url.split('@')[-1] if '@' in db_url else db_url}")

    engine = create_engine(db_url, echo=False, pool_pre_ping=True)

    # Test connectivity
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[DB] Connection successful.")
    except Exception as exc:
        print(f"[ERROR] Cannot connect to database: {exc}")
        sys.exit(1)

    # Optionally drop and recreate
    if args.replace:
        drop_tables(engine)

    create_schema(engine)
    load_dataset(engine, limit=args.limit, replace=args.replace)


if __name__ == "__main__":
    main()
