CREATE TEMP TABLE batch_changes ON COMMIT DROP AS
SELECT
    incoming.event_id,
    incoming.happened_at,
    incoming.source_updated_at,
    incoming.magnitude,
    incoming.place,
    incoming.longitude,
    incoming.latitude,
    incoming.depth_km,
    ROW(incoming.happened_at, incoming.magnitude, incoming.place,
        incoming.longitude, incoming.latitude, incoming.depth_km)
        IS DISTINCT FROM
    ROW(current.happened_at, current.magnitude, current.place,
        current.longitude, current.latitude, current.depth_km) AS changed
FROM stg.earthquake_observations AS incoming
LEFT JOIN ods.earthquakes AS current USING (event_id)
WHERE incoming.batch_id = %(batch_id)s
  AND (current.event_id IS NULL OR incoming.source_updated_at > current.source_updated_at);

UPDATE ods.earthquake_history AS history
SET valid_to = incoming.source_updated_at
FROM batch_changes AS incoming
WHERE history.event_id = incoming.event_id
  AND history.is_current
  AND incoming.changed;

INSERT INTO ods.earthquake_history (
    event_id, happened_at, magnitude, place, longitude, latitude, depth_km, valid_from
)
SELECT event_id, happened_at, magnitude, place, longitude, latitude, depth_km, source_updated_at
FROM batch_changes
WHERE changed;

INSERT INTO ods.earthquakes (
    event_id, happened_at, source_updated_at, magnitude, place, longitude, latitude, depth_km
)
SELECT event_id, happened_at, source_updated_at, magnitude, place, longitude, latitude, depth_km
FROM batch_changes
ON CONFLICT (event_id) DO UPDATE SET
    happened_at = EXCLUDED.happened_at,
    source_updated_at = EXCLUDED.source_updated_at,
    magnitude = EXCLUDED.magnitude,
    place = EXCLUDED.place,
    longitude = EXCLUDED.longitude,
    latitude = EXCLUDED.latitude,
    depth_km = EXCLUDED.depth_km;

INSERT INTO ods.applied_batches (batch_id) VALUES (%(batch_id)s);

SELECT count(*), count(*) FILTER (WHERE changed) FROM batch_changes;
