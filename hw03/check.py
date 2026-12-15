import sqlite3

import pandas as pd
from dotenv import dotenv_values

db = sqlite3.connect(dotenv_values(".env")["DB_PATH"])
daily = pd.read_sql("SELECT * FROM daily_quakes ORDER BY day, mag_group", db)
assert not daily.empty
assert not daily.isna().any().any()
assert not daily.duplicated(["day", "mag_group"]).any()
print("Ключ и обязательные поля - ok")

data = pd.read_sql("SELECT * FROM earthquakes", db)
data = data[data.day.str.startswith("2024-01") & data.magnitude.between(5, 10)]
data["mag_group"] = data.magnitude.astype(int)
expected = data.groupby(["day", "mag_group"], as_index=False).agg(
    events=("event_id", "nunique"),
    max_mag=("magnitude", "max"),
    depth_sum=("depth_km", "sum")
)
pd.testing.assert_frame_equal(daily, expected)
print("Число событий, максимум магнитуды и сумма глубин по всем группам - ok")

print(daily.head().to_string(index=False))
sql = """
SELECT SUM(events) AS events, MAX(max_mag) AS max_mag,
       ROUND(SUM(depth_sum) / SUM(events), 1) AS avg_depth_km
FROM daily_quakes
WHERE day BETWEEN '2024-01-16' AND '2024-01-31'
"""
print(sql)
print(pd.read_sql(sql, db).to_string(index=False))
db.close()
