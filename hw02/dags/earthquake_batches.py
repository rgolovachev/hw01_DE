import hashlib
import json
import re
from contextlib import closing
from datetime import timedelta
from pathlib import Path

import pendulum
import psycopg2
from airflow.decorators import dag, task
from airflow.exceptions import AirflowFailException
from airflow.models.param import Param
from airflow.operators.bash import BashOperator
from airflow.operators.python import get_current_context
from psycopg2.extras import Json

PROJECT_DIR = Path(__file__).resolve().parents[1]


def get_batch_id():
    return get_current_context()["params"]["batch_id"]


@dag(
    schedule=None,
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=15)},
    params={"batch_id": Param("batch_01", type="string", pattern=r"^[a-zA-Z0-9_]+$")},
)
def earthquake_batches():
    @task
    def extract_batch():
        batch_id = get_batch_id()
        if not re.fullmatch(r"[a-zA-Z0-9_]+", batch_id):
            raise AirflowFailException(f"Invalid batch_id: {batch_id}")

        path = PROJECT_DIR / "sample_data" / f"{batch_id}.geojson"
        data = path.read_bytes()
        checksum = hashlib.sha256(data).hexdigest()
        events = json.loads(data)["features"]

        with closing(psycopg2.connect("")) as conn, conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO raw.batches (batch_id, file_sha256)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                RETURNING batch_id
                """,
                (batch_id, checksum),
            )
            if cur.fetchone() is None:
                cur.execute("SELECT file_sha256 FROM raw.batches WHERE batch_id = %s", (batch_id,))
                if cur.fetchone()[0] != checksum:
                    raise AirflowFailException(f"{batch_id}: file changed, use a new batch_id")
                print(f"{batch_id}: raw already loaded, {len(events)} rows in file")
                return

            cur.executemany(
                "INSERT INTO raw.earthquake_events VALUES (%s, %s, %s)",
                [(batch_id, number, Json(event)) for number, event in enumerate(events, 1)],
            )
        print(f"{batch_id}: saved {len(events)} raw rows")

    build_dbt_models = BashOperator(
        task_id="build_dbt_models",
        bash_command=(
            '"${DBT_BIN:-/home/airflow/dbt-venv/bin/dbt}" run '
            '--project-dir "$DBT_PROJECT_DIR" --profiles-dir "$DBT_PROJECT_DIR" '
            '--target-path "$PWD/target" --log-path "$PWD/logs"'
        ),
        env={"DBT_PROJECT_DIR": str(PROJECT_DIR / "dbt")},
        append_env=True,
        do_xcom_push=False,
    )

    @task
    def validate_batch():
        batch_id = get_batch_id()
        with closing(psycopg2.connect("")) as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*),
                       count(event_id) - count(DISTINCT event_id),
                       count(*) FILTER (WHERE NOT is_valid)
                FROM stg.earthquake_observations
                WHERE batch_id = %s
                """,
                (batch_id,),
            )
            rows, duplicates, invalid = cur.fetchone()

        result = f"{batch_id}: rows={rows}, duplicates={duplicates}, invalid={invalid}"
        if not rows or duplicates or invalid:
            raise AirflowFailException(f"Data quality check failed: {result}")
        print(f"Data quality check passed: {result}")

    @task
    def apply_batch():
        batch_id = get_batch_id()
        sql = (PROJECT_DIR / "sql" / "apply_batch.sql").read_text()
        with closing(psycopg2.connect("")) as conn, conn, conn.cursor() as cur:
            cur.execute("LOCK TABLE ods.earthquakes IN SHARE ROW EXCLUSIVE MODE")
            cur.execute("SELECT 1 FROM ods.applied_batches WHERE batch_id = %s", (batch_id,))
            if cur.fetchone() is not None:
                print(f"{batch_id}: already applied, skipped")
                return

            cur.execute(sql, {"batch_id": batch_id})
            applied, versions = cur.fetchone()
        print(f"{batch_id}: applied {applied} changes, added {versions} history versions")

    extract_batch() >> build_dbt_models >> validate_batch() >> apply_batch()


earthquake_batches()
