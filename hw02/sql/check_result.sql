SELECT batch_id, count(*) AS raw_rows
FROM raw.earthquake_events
GROUP BY batch_id
ORDER BY batch_id;

SELECT batch_id FROM ods.applied_batches ORDER BY batch_id;

SELECT count(*) AS ods_rows, count(DISTINCT event_id) AS unique_events
FROM ods.earthquakes;

SELECT count(*) AS history_rows,
       count(*) FILTER (WHERE is_current) AS current_versions
FROM ods.earthquake_history;

SELECT event_id, happened_at, magnitude FROM ods.earthquakes ORDER BY happened_at;

SELECT event_id, magnitude, valid_from, valid_to, is_current
FROM ods.earthquake_history
WHERE event_id = 'us6000m0xm'
ORDER BY valid_from;

WITH history AS (
    SELECT valid_to, lead(valid_from) OVER (PARTITION BY event_id ORDER BY valid_from) AS next_start
    FROM ods.earthquake_history
)
SELECT count(*) AS overlapping_intervals
FROM history
WHERE next_start IS NOT NULL AND (valid_to IS NULL OR valid_to > next_start);
