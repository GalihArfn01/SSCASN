-- Schema Postgres untuk SSCASN Search Engine (Vercel + Neon).
-- Dijalankan otomatis oleh scripts/import_to_db.py (idempoten).
-- Struktur mengikuti PRD Bab 8 + field hasil discovery + kamus Kemendagri.

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    nama_event TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS institutions (
    id BIGSERIAL PRIMARY KEY,
    nama TEXT NOT NULL UNIQUE,
    jenis_instansi TEXT NOT NULL DEFAULT 'PUSAT'
);

CREATE TABLE IF NOT EXISTS positions (
    id BIGSERIAL PRIMARY KEY,
    kode TEXT NOT NULL UNIQUE,
    nama TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS regions (
    kode TEXT PRIMARY KEY,
    nama TEXT NOT NULL,
    level SMALLINT NOT NULL,
    parent_code TEXT,
    nama_normalized TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS regions_parent_idx ON regions (parent_code);
CREATE INDEX IF NOT EXISTS regions_nama_idx ON regions (nama_normalized);

CREATE TABLE IF NOT EXISTS job_descriptions (
    sha256 CHAR(64) PRIMARY KEY,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS requirements (
    id TEXT PRIMARY KEY,
    nama TEXT NOT NULL,
    mandatory INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS formations (
    external_id TEXT PRIMARY KEY,
    event_id TEXT REFERENCES events (event_id),
    rekrutmen_id TEXT,
    institution_id BIGINT REFERENCES institutions (id),
    position_id BIGINT REFERENCES positions (id),
    formation_name TEXT,
    formation_type TEXT,
    unit_name TEXT,
    lokasi_formasi TEXT,
    total_quota INTEGER,
    qualification_description TEXT,
    pendidikan_group TEXT,
    pendidikan_list JSONB,
    is_disabilitas BOOLEAN,
    is_butuh_str BOOLEAN,
    usia_min INTEGER,
    usia_max INTEGER,
    penghasilan_min BIGINT,
    penghasilan_max BIGINT,
    jobdesc_sha CHAR(64) REFERENCES job_descriptions (sha256),
    source_url TEXT,
    source_status TEXT NOT NULL DEFAULT 'ACTIVE',
    record_hash CHAR(64) NOT NULL,
    last_synced_at TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ,
    search_document TEXT,
    search_tsv TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('simple', coalesce(search_document, ''))
    ) STORED,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS formations_search_idx ON formations USING GIN (search_tsv);
CREATE INDEX IF NOT EXISTS formations_instansi_idx ON formations (institution_id);
CREATE INDEX IF NOT EXISTS formations_type_idx ON formations (formation_type);
CREATE INDEX IF NOT EXISTS formations_quota_idx ON formations (total_quota);
CREATE INDEX IF NOT EXISTS formations_synced_idx ON formations (last_synced_at);

CREATE TABLE IF NOT EXISTS formation_educations (
    id BIGSERIAL PRIMARY KEY,
    formation_id TEXT NOT NULL REFERENCES formations (external_id) ON DELETE CASCADE,
    education_level TEXT NOT NULL,
    jurusan TEXT NOT NULL,
    major_normalized TEXT NOT NULL,
    is_wildcard BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX IF NOT EXISTS formation_educations_formation_idx ON formation_educations (formation_id);
CREATE INDEX IF NOT EXISTS formation_educations_major_idx ON formation_educations (major_normalized);
CREATE INDEX IF NOT EXISTS formation_educations_level_idx ON formation_educations (education_level);

CREATE TABLE IF NOT EXISTS formation_locations (
    formation_id TEXT NOT NULL REFERENCES formations (external_id) ON DELETE CASCADE,
    region_code TEXT NOT NULL REFERENCES regions (kode),
    raw_segment TEXT,
    PRIMARY KEY (formation_id, region_code)
);
CREATE INDEX IF NOT EXISTS formation_locations_region_idx ON formation_locations (region_code);

CREATE TABLE IF NOT EXISTS formation_requirements (
    formation_id TEXT NOT NULL REFERENCES formations (external_id) ON DELETE CASCADE,
    requirement_id TEXT NOT NULL REFERENCES requirements (id),
    PRIMARY KEY (formation_id, requirement_id)
);

CREATE TABLE IF NOT EXISTS sync_logs (
    id BIGSERIAL PRIMARY KEY,
    sync_type TEXT NOT NULL,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    status TEXT NOT NULL,
    total_fetched INTEGER NOT NULL DEFAULT 0,
    total_inserted INTEGER NOT NULL DEFAULT 0,
    total_updated INTEGER NOT NULL DEFAULT 0,
    total_unchanged INTEGER NOT NULL DEFAULT 0,
    total_failed INTEGER NOT NULL DEFAULT 0,
    total_duplicates INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
