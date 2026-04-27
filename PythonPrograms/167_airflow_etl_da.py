"""
167_airflow_etl_dag.py
ETL DAG: Extract from REST API -> Transform -> Load to Postgres
Schedule: daily. Retries + SLA + data quality checks.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any
import json
import requests
from airflow.decorators import dag, task
from airflow.providers.http.hooks.http import HttpHook
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.models import Variable
from airflow.exceptions import AirflowSkipException

# ==================== DAG CONFIG ====================
default_args = {
    "owner": "data-team",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=1),
    "sla": timedelta(minutes=30), # Task should finish within 30min
}

@dag(
    dag_id="167_api_to_postgres_etl",
    default_args=default_args,
    description="ETL: users API -> transform -> Postgres",
    schedule="@daily", # cron: 0 0 * * * or timedelta(days=1)
    start_date=datetime(2026, 4, 1),
    catchup=False, # don't backfill on first run
    tags=["etl", "api", "postgres"],
)
def etl_dag():

    @task(retries=5, retry_delay=timedelta(seconds=10))
    def extract_users() -> List[Dict[str, Any]]:
        """
        Extract: GET https://jsonplaceholder.typicode.com/users
        Returns list of dicts via XCom. Retries on HTTP 5xx.
        """
        http = HttpHook(method="GET", http_conn_id="http_default")
        # /users returns 10 fake users
        resp = http.run(endpoint="/users")
        if resp.status_code!= 200:
            raise ValueError(f"API failed: {resp.status_code} {resp.text}")

        data = resp.json()
        print(f"Extracted {len(data)} users")
        if not data:
            raise AirflowSkipException("No data from API") # skip downstream
        return data

    @task
    def transform_users(raw_users: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Transform: flatten nested, rename, type cast, add load_ts
        """
        transformed = []
        load_ts = datetime.utcnow().isoformat()

        for u in raw_users:
            # Flatten address + company
            row = {
                "user_id": int(u["id"]),
                "name": u["name"],
                "username": u["username"],
                "email": u["email"],
                "phone": u.get("phone"),
                "website": u.get("website"),
                "city": u["address"]["city"],
                "zipcode": u["address"]["zipcode"],
                "company": u["company"]["name"],
                "load_ts": load_ts,
            }
            # Data quality: skip invalid email
            if "@" not in row["email"]:
                print(f"Skip user {row['user_id']}: bad email")
                continue
            transformed.append(row)

        print(f"Transformed {len(transformed)} rows")
        if not transformed:
            raise AirflowSkipException("No rows after transform")
        return transformed

    @task
    def create_table_if_not_exists():
        """DDL: ensure target table exists"""
        pg = PostgresHook(postgres_conn_id="postgres_default")
        sql = """
        CREATE TABLE IF NOT EXISTS users_api (
            user_id INT PRIMARY KEY,
            name TEXT,
            username TEXT,
            email TEXT,
            phone TEXT,
            website TEXT,
            city TEXT,
            zipcode TEXT,
            company TEXT,
            load_ts TIMESTAMP
        );
        """
        pg.run(sql)

    @task
    def load_users(rows: List[Dict[str, Any]]):
        """
        Load: bulk insert with PostgresHook. Upsert on conflict.
        """
        if not rows:
            raise AirflowSkipException("No rows to load")

        pg = PostgresHook(postgres_conn_id="postgres_default")

        # Build insert with ON CONFLICT DO UPDATE = upsert
        cols = rows[0].keys()
        col_names = ", ".join(cols)
        placeholders = ", ".join(["%s"] * len(cols))
        update_clause = ", ".join([f"{c}=EXCLUDED.{c}" for c in cols if c!= "user_id"])

        sql = f"""
        INSERT INTO users_api ({col_names}) VALUES ({placeholders})
        ON CONFLICT (user_id) DO UPDATE SET {update_clause};
        """
        values = [tuple(r[c] for c in cols) for r in rows]

        pg.insert_rows(table="users_api", rows=values, target_fields=list(cols), commit_every=1000)
        # Alternative: pg.run(sql, parameters=values) but insert_rows handles executemany
        print(f"Loaded {len(rows)} rows to users_api")

    @task
    def data_quality_check():
        """Post-load check: fail if row count < expected"""
        pg = PostgresHook(postgres_conn_id="postgres_default")
        count = pg.get_first("SELECT COUNT(*) FROM users_api")[0]
        min_expected = int(Variable.get("min_user_count", default_var=1))
        print(f"Row count: {count}, min_expected: {min_expected}")
        if count < min_expected:
            raise ValueError(f"Data quality failed: {count} < {min_expected}")

    # ==================== DAG FLOW ====================
    raw = extract_users()
    clean = transform_users(raw)
    tbl = create_table_if_not_exists()
    load = load_users(clean)
    dq = data_quality_check()

    # Dependencies: table must exist before load
    tbl >> load
    load >> dq

# Instantiate DAG
etl_dag()