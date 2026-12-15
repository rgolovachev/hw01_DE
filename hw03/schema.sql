CREATE TABLE IF NOT EXISTS earthquakes (
    event_id TEXT PRIMARY KEY NOT NULL,
    day TEXT NOT NULL,
    magnitude REAL NOT NULL,
    depth_km REAL NOT NULL,
    source_updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_day ON earthquakes(day);

CREATE TABLE IF NOT EXISTS daily_quakes (
    day TEXT NOT NULL,
    mag_group INTEGER NOT NULL,
    events INTEGER NOT NULL,
    max_mag REAL NOT NULL,
    depth_sum REAL NOT NULL,
    PRIMARY KEY (day, mag_group)
);
