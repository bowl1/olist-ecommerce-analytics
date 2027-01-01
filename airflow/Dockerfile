FROM apache/airflow:2.10.5-python3.12
COPY airflow/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir "apache-airflow==2.10.5" -r /tmp/requirements.txt
USER root
RUN python -m venv /opt/dbt && /opt/dbt/bin/pip install --no-cache-dir 'dbt-core>=1.9,<1.10' 'dbt-snowflake>=1.9,<1.10'
USER airflow
