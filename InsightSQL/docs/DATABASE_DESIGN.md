# Database Design 🗄️

This document describes the schema design, tables, data types, primary and foreign key relationships, indexes, database constraints, and storage strategy for the InsightSQL AI platform.

---

## 1. Entity Relationship (ER) Diagrams

### Placement Analytics Schema
```mermaid
erDiagram
    students {
        int student_id PK
        varchar name
        varchar branch
        numeric cgpa
        text skills
    }
    companies {
        int company_id PK
        varchar company_name UK
        numeric package
    }
    placements {
        int placement_id PK
        int student_id FK
        int company_id FK
        int year
    }
    raw_hf_placement_records {
        int id PK
        varchar CGPA
        varchar Internships
        varchar Projects
        varchar AptitudeTestScore
        varchar SoftSkillsRating
        varchar PlacementStatus
    }

    students ||--o{ placements : "hires"
    companies ||--o{ placements : "places_at"
```

### Spotify Music Analytics Schema
```mermaid
erDiagram
    artists {
        int artist_id PK
        varchar artist_name UK
    }
    genres {
        int genre_id PK
        varchar genre_name UK
    }
    tracks {
        varchar track_id PK
        varchar track_name
        varchar album_name
        int artist_id FK
        int genre_id FK
        int popularity
        int duration_ms
        boolean explicit
        numeric danceability
        numeric energy
        numeric loudness
        numeric speechiness
        numeric acousticness
        numeric instrumentalness
        numeric liveness
        numeric valence
        numeric tempo
        int time_signature
    }

    artists ||--o{ tracks : "performs"
    genres ||--o{ tracks : "categorizes"
```

---

## 2. Table Specifications

### Subsystem: Placement Analytics

#### Table: `students`
Stores normalized demographic and academic metrics for campus recruitment.
*   `student_id` (SERIAL, PRIMARY KEY): Unique identifier.
*   `name` (VARCHAR(120), NOT NULL): Full name.
*   `branch` (VARCHAR(20), NOT NULL): Engineering stream (e.g. `'CSE'`, `'ECE'`).
*   `cgpa` (NUMERIC(3, 2), NOT NULL): Grade point average (constrained between `0.00` and `10.00`).
*   `skills` (TEXT, NULL): Comma-separated or descriptive technical attributes.

#### Table: `companies`
Stores corporate recruiters and compensation packages.
*   `company_id` (SERIAL, PRIMARY KEY): Unique identifier.
*   `company_name` (VARCHAR(160), NOT NULL, UNIQUE): Corporate name.
*   `package` (NUMERIC(10, 2), NOT NULL): Package in LPA (constrained to be `>= 0`).

#### Table: `placements`
Connective transaction table mapping students to corporate placements.
*   `placement_id` (SERIAL, PRIMARY KEY): Unique identifier.
*   `student_id` (INTEGER, NOT NULL, FOREIGN KEY referencing `students` on delete CASCADE).
*   `company_id` (INTEGER, NOT NULL, FOREIGN KEY referencing `companies` on delete CASCADE).
*   `year` (INTEGER, NOT NULL): Placement recruitment year (constrained to be `>= 2000`).
*   *Unique Constraint:* `UNIQUE (student_id, company_id, year)` to prevent duplicate records.

---

### Subsystem: Spotify Music Analytics

#### Table: `artists`
Lookup list of unique musical creators.
*   `artist_id` (SERIAL, PRIMARY KEY): Unique identifier.
*   `artist_name` (VARCHAR(500), NOT NULL, UNIQUE): Artist display name.

#### Table: `genres`
Lookup list of music classifications.
*   `genre_id` (SERIAL, PRIMARY KEY): Unique identifier.
*   `genre_name` (VARCHAR(200), NOT NULL, UNIQUE): Music genre category.

#### Table: `tracks`
Fact table detailing track configurations and audio analytics.
*   `track_id` (VARCHAR(50), PRIMARY KEY): Spotify track identifier hash.
*   `track_name` (VARCHAR(500), NOT NULL): Song title.
*   `album_name` (VARCHAR(500), NULL): Album title.
*   `artist_id` (INTEGER, FOREIGN KEY referencing `artists`).
*   `genre_id` (INTEGER, FOREIGN KEY referencing `genres`).
*   `popularity` (INTEGER, DEFAULT 0): Popularity index (0-100).
*   `duration_ms` (INTEGER): Length of track.
*   `explicit` (BOOLEAN, DEFAULT FALSE): Parental warning tag.
*   `danceability` (NUMERIC(5,3)): Track rhythm stability.
*   `energy` (NUMERIC(5,3)): Intensity index.
*   `loudness` (NUMERIC(7,3)): Overall loudness in decibels (dB).
*   `speechiness` (NUMERIC(5,3)), `acousticness` (NUMERIC(5,3)), `instrumentalness` (NUMERIC(8,6)), `liveness` (NUMERIC(5,3)), `valence` (NUMERIC(5,3)), `tempo` (NUMERIC(7,3)), `time_signature` (INTEGER).

---

## 3. Index Strategy
To optimize analytical aggregate runs and joins, the system indexes key foreign columns:
*   `idx_students_branch` ON `students(branch)`
*   `idx_placements_year` ON `placements(year)`
*   `idx_placements_student` ON `placements(student_id)`
*   `idx_placements_company` ON `placements(company_id)`
*   `idx_tracks_artist_id` ON `tracks(artist_id)`
*   `idx_tracks_genre_id` ON `tracks(genre_id)`
*   `idx_tracks_popularity` ON `tracks(popularity DESC)`
*   `idx_artists_name` ON `artists(artist_name)`
*   `idx_genres_name` ON `genres(genre_name)`
