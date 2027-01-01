from pathlib import Path

import pytest


def test_one_replay_dag():
    pytest.importorskip("airflow.models")
    from airflow.models import DagBag

    bag = DagBag(str(Path(__file__).parents[1] / "dags"), include_examples=False)
    assert not bag.import_errors, bag.import_errors
    assert set(bag.dags) == {"olist_pipeline"}
    dag = bag.dags["olist_pipeline"]
    assert len(dag.tasks) == 3 and dag.schedule_interval is None
    assert not dag.catchup and dag.max_active_runs == 1
    dag.params.validate()  # Validate the default historical month against JSON Schema.
    assert dag.get_task("load_snowflake").upstream_task_ids == {"prepare_csv"}
    assert dag.get_task("dbt_build").upstream_task_ids == {"load_snowflake"}
    for task in dag.tasks:
        assert task.retries == 2 and task.execution_timeout is not None
