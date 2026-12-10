SELECT
    *,
    COALESCE(
        event_id IS NOT NULL
        AND source_updated_at >= happened_at
        AND magnitude BETWEEN 5 AND 10
        AND longitude BETWEEN -180 AND 180
        AND latitude BETWEEN -90 AND 90
        AND depth_km IS NOT NULL,
        false
    ) AS is_valid
FROM {{ ref('parsed_earthquakes') }}
