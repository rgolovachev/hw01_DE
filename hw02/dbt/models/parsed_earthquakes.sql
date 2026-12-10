SELECT
    batch_id,
    NULLIF(btrim(payload->>'id'), '') AS event_id,
    to_timestamp((payload #>> '{properties,time}')::double precision / 1000) AS happened_at,
    to_timestamp((payload #>> '{properties,updated}')::double precision / 1000) AS source_updated_at,
    (payload #>> '{properties,mag}')::double precision AS magnitude,
    NULLIF(btrim(payload #>> '{properties,place}'), '') AS place,
    (payload #>> '{geometry,coordinates,0}')::double precision AS longitude,
    (payload #>> '{geometry,coordinates,1}')::double precision AS latitude,
    (payload #>> '{geometry,coordinates,2}')::double precision AS depth_km
FROM {{ source('raw', 'earthquake_events') }}
