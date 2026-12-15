import csv
import sqlite3
import sys
from pathlib import Path

from dotenv import dotenv_values

db = sqlite3.connect(dotenv_values(".env")["DB_PATH"])
db.executescript(Path("schema.sql").read_text())
daily_sql = Path("daily.sql").read_text()

days = set()
with db, open(sys.argv[1]) as file:
    for row in csv.DictReader(file):
        old = db.execute(
            "SELECT day, source_updated_at FROM earthquakes WHERE event_id = ?",
            (row["event_id"],)
        ).fetchone()

        if old:
            if row["source_updated_at"] <= old[1]:
                continue
            days.add(old[0])

        db.execute("""
            INSERT OR REPLACE INTO earthquakes
            VALUES (:event_id, :day, :magnitude, :depth_km, :source_updated_at)
        """, row)
        days.add(row["day"])

    for day in days:
        db.execute("DELETE FROM daily_quakes WHERE day = ?", (day,))
        db.execute("INSERT INTO daily_quakes " + daily_sql, (day,))

print(sys.argv[1], "- пересчитано дней:", len(days))
rows, total = db.execute("SELECT COUNT(*), SUM(events) FROM daily_quakes").fetchone()
print("Строк в витрине:", rows, "Событий:", total)
db.close()
