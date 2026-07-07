-- ============================================================
-- Spotify Tracks Dataset — Normalized PostgreSQL Schema
-- Source: maharshipandya/spotify-tracks-dataset (Hugging Face)
-- ============================================================

-- Artists lookup table
CREATE TABLE IF NOT EXISTS artists (
    artist_id SERIAL PRIMARY KEY,
    artist_name VARCHAR(500) NOT NULL UNIQUE
);

-- Genres lookup table
CREATE TABLE IF NOT EXISTS genres (
    genre_id SERIAL PRIMARY KEY,
    genre_name VARCHAR(200) NOT NULL UNIQUE
);

-- Tracks fact table
CREATE TABLE IF NOT EXISTS tracks (
    track_id VARCHAR(50) PRIMARY KEY,
    track_name VARCHAR(500) NOT NULL,
    album_name VARCHAR(500),
    artist_id INTEGER REFERENCES artists(artist_id),
    genre_id INTEGER REFERENCES genres(genre_id),
    popularity INTEGER DEFAULT 0,
    duration_ms INTEGER,
    explicit BOOLEAN DEFAULT FALSE,
    danceability NUMERIC(5,3),
    energy NUMERIC(5,3),
    loudness NUMERIC(7,3),
    speechiness NUMERIC(5,3),
    acousticness NUMERIC(5,3),
    instrumentalness NUMERIC(8,6),
    liveness NUMERIC(5,3),
    valence NUMERIC(5,3),
    tempo NUMERIC(7,3),
    time_signature INTEGER
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_tracks_artist_id ON tracks(artist_id);
CREATE INDEX IF NOT EXISTS idx_tracks_genre_id ON tracks(genre_id);
CREATE INDEX IF NOT EXISTS idx_tracks_popularity ON tracks(popularity DESC);
CREATE INDEX IF NOT EXISTS idx_artists_name ON artists(artist_name);
CREATE INDEX IF NOT EXISTS idx_genres_name ON genres(genre_name);
