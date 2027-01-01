import csv
import json
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pytest
from extract.export_powerbi import TABLES, export


def test_six_tables_keep_null_and_boolean_values(tmp_path):
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.description = [("DATE_KEY",), ("IS_LATE",)]
    cursor.fetchmany.side_effect = [
        value
        for _ in TABLES
        for value in ([(date(2018, 1, 1), False), (date(2018, 1, 2), None)], [])
    ]
    path = Path(export(tmp_path, conn))
    assert len(list(path.glob("*.csv"))) == 6
    assert (tmp_path / "latest.txt").read_text() == path.name
    with (path / "fct_order_delivery.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["is_late"] == "False"
    assert rows[1]["is_late"] == ""
    assert json.loads((path / "manifest.json").read_text())["rows"]["fct_order_delivery"] == 2
    statements = [call.args[0] for call in cursor.execute.call_args_list]
    assert set(statements) == {f"SELECT * FROM ECOMMERCE.MARTS.{t.upper()}" for t in TABLES}


def test_incomplete_export_does_not_publish(tmp_path):
    (tmp_path / "latest.txt").write_text("previous-export")
    conn = Mock()
    conn.cursor.return_value.execute.side_effect = RuntimeError("No connection")
    with pytest.raises(RuntimeError):
        export(tmp_path, conn)
    assert (tmp_path / "latest.txt").read_text() == "previous-export"
