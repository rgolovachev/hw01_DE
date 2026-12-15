import sqlite3
from pathlib import Path

from dotenv import dotenv_values


def count_step():
    global steps
    steps += 1


db = sqlite3.connect(dotenv_values(".env")["DB_PATH"])
sql = Path("daily.sql").read_text()
day = ("2024-01-01",)
print("SQLite", sqlite3.sqlite_version, "День:", day[0])
print(sql)

for query in [sql.replace("FROM earthquakes", "FROM earthquakes NOT INDEXED"), sql]:
    for row in db.execute("EXPLAIN QUERY PLAN " + query, day):
        print(row[3])
    steps = 0
    db.set_progress_handler(count_step, 1)
    result = db.execute(query, day).fetchall()
    db.set_progress_handler(None, 0)
    print(result)
    print("Шагов SQLite:", steps)

db.close()
