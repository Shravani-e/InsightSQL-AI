CREATE TABLE IF NOT EXISTS students (
    student_id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    branch VARCHAR(20) NOT NULL,
    cgpa NUMERIC(3, 2) NOT NULL CHECK (cgpa >= 0 AND cgpa <= 10),
    skills TEXT
);

CREATE TABLE IF NOT EXISTS companies (
    company_id SERIAL PRIMARY KEY,
    company_name VARCHAR(160) NOT NULL UNIQUE,
    package NUMERIC(10, 2) NOT NULL CHECK (package >= 0)
);

CREATE TABLE IF NOT EXISTS placements (
    placement_id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    year INTEGER NOT NULL CHECK (year >= 2000),
    UNIQUE (student_id, company_id, year)
);

CREATE INDEX IF NOT EXISTS idx_students_branch ON students(branch);
CREATE INDEX IF NOT EXISTS idx_placements_year ON placements(year);
CREATE INDEX IF NOT EXISTS idx_placements_student ON placements(student_id);
CREATE INDEX IF NOT EXISTS idx_placements_company ON placements(company_id);
