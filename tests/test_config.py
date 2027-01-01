import os
from unittest.mock import Mock

import pytest

from extract import config, run_dbt


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    for key in [
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_ROLE",
        "SNOWFLAKE_PRIVATE_KEY_PATH",
    ]:
        monkeypatch.delenv(key, raising=False)
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets/key.p8").touch()  # No real credential is used.
    (tmp_path / ".env").write_text(
        "SNOWFLAKE_ACCOUNT=example-account\nSNOWFLAKE_USER=example_user\n"
        "SNOWFLAKE_PRIVATE_KEY_PATH=secrets/key.p8\nSNOWFLAKE_ROLE=SYSADMIN\n"
    )
    yield tmp_path
    for key in [
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_ROLE",
        "SNOWFLAKE_PRIVATE_KEY_PATH",
    ]:
        os.environ.pop(key, None)


def test_env_read_from_project_root_not_current_directory(project, tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    settings = config.snowflake_settings()
    assert settings["account"] == "example-account"
    assert settings["private_key_file"] == str(project / "secrets/key.p8")


def test_shell_and_docker_settings_take_precedence(project, monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "shell-account")
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_PATH", str(project / "secrets/key.p8"))
    assert config.snowflake_settings()["account"] == "shell-account"


def test_blank_account_is_reported_before_connecting(project):
    (project / ".env").write_text("SNOWFLAKE_ACCOUNT=\n")
    with pytest.raises(ValueError, match="SNOWFLAKE_ACCOUNT"):
        config.snowflake_settings()


def test_dbt_inherits_env_and_propagates_exit_status(project, monkeypatch):
    monkeypatch.setattr(run_dbt, "PROJECT_ROOT", project)
    executable = project / "bin/dbt"
    executable.parent.mkdir()
    executable.touch()
    monkeypatch.setattr(run_dbt.sys, "executable", str(project / "bin/python"))
    captured = {}

    def run(command, **kwargs):
        captured["command"] = command
        captured["account"] = os.environ.get("SNOWFLAKE_ACCOUNT")
        return Mock(returncode=7)

    monkeypatch.setattr(run_dbt.subprocess, "run", run)
    assert run_dbt.main(["build", "--select", "dim_product"]) == 7
    assert captured["account"] == "example-account"
    assert captured["command"] == [
        str(executable),
        "build",
        "--select",
        "dim_product",
        "--project-dir",
        str(project / "dbt"),
        "--profiles-dir",
        str(project / "dbt"),
    ]
