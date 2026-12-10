CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS ods;

CREATE TABLE IF NOT EXISTS raw.batches (
    batch_id TEXT PRIMARY KEY,
    file_sha256 TEXT NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.earthquake_events (
    batch_id TEXT NOT NULL REFERENCES raw.batches(batch_id),
    row_number INTEGER NOT NULL,
    payload JSONB NOT NULL,
    PRIMARY KEY (batch_id, row_number)
);

CREATE TABLE IF NOT EXISTS ods.earthquakes (
    event_id TEXT PRIMARY KEY,
    happened_at TIMESTAMPTZ NOT NULL,
    source_updated_at TIMESTAMPTZ NOT NULL,
    magnitude DOUBLE PRECISION NOT NULL,
    place TEXT,
    longitude DOUBLE PRECISION NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    depth_km DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS ods.earthquake_history (
    event_id TEXT NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL,
    magnitude DOUBLE PRECISION NOT NULL,
    place TEXT,
    longitude DOUBLE PRECISION NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    depth_km DOUBLE PRECISION NOT NULL,
    valid_from TIMESTAMPTZ NOT NULL,
    valid_to TIMESTAMPTZ,
    is_current BOOLEAN GENERATED ALWAYS AS (valid_to IS NULL) STORED,
    PRIMARY KEY (event_id, valid_from),
    CHECK (valid_to IS NULL OR valid_from < valid_to)
);

CREATE UNIQUE INDEX IF NOT EXISTS earthquake_history_current_idx
    ON ods.earthquake_history (event_id)
    WHERE valid_to IS NULL;

CREATE TABLE IF NOT EXISTS ods.applied_batches (
    batch_id TEXT PRIMARY KEY REFERENCES raw.batches(batch_id),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
