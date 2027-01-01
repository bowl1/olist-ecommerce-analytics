"""Manually replay a historical month through one three-task DAG."""

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator


def prepare_files(**context):
    from extract.prepare import prepare

    return prepare(
        "/opt/project/data/source", "/opt/project/data/prepared", context["params"]["month"]
    )


def load_raw(**context):
    from extract.load_snowflake import load_snapshot

    load_snapshot(context["ti"].xcom_pull(task_ids="prepare_csv"))


with DAG(
    "olist_pipeline",
    description="Historical Olist snapshot: prepare, load, dbt build.",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["beginner", "ecommerce"],
    params={"month": Param("2018-01", type="string", pattern=r"^\d{4}-\d{2}$")},
    default_args={
        "owner": "ecommerce-learner",
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
        "execution_timeout": timedelta(minutes=30),
    },
) as dag:
    prepared = PythonOperator(task_id="prepare_csv", python_callable=prepare_files)
    loaded = PythonOperator(task_id="load_snowflake", python_callable=load_raw)
    built = BashOperator(
        task_id="dbt_build",
        bash_command="cd /opt/project/dbt && /opt/dbt/bin/dbt build --profiles-dir .",
    )
    prepared >> loaded >> built
