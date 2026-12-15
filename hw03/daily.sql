SELECT day, CAST(magnitude AS INTEGER) AS mag_group,
       COUNT(*) AS events, MAX(magnitude) AS max_mag, SUM(depth_km) AS depth_sum
FROM earthquakes
WHERE day = ?
  AND day BETWEEN '2024-01-01' AND '2024-01-31'
  AND magnitude BETWEEN 5 AND 10
GROUP BY day, mag_group
