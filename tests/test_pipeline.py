import csv
import json
from decimal import Decimal
from unittest.mock import Mock

import pytest

from extract.prepare import normalize, prepare, read_snapshot
from extract.load_snowflake import bind, load_snapshot
from extract.schema import TABLES


def change(source, table, mutate):
    path = source / TABLES[table]["file"]
    with path.open() as f:
        rows = list(csv.DictReader(f))
    mutate(rows)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TABLES[table]["columns"])
        writer.writeheader()
        writer.writerows(rows)


def test_month_snapshot_preserves_orders_without_items_and_cross_month_delivery(source, tmp_path):
    path = prepare(source, tmp_path / "prepared", "2018-01")
    tables = read_snapshot(path)
    assert [r["order_id"] for r in tables["orders"]] == ["o1", "o2"]
    assert len(tables["order_items"]) == 2
    assert len(tables["customers"]) == 2
    assert len(tables["sellers"]) == 1
    assert tables["orders"][0]["order_delivered_customer_date"].startswith("2018-02")
    assert tables["customers"][0]["customer_zip_code_prefix"] == "01234"
    assert tables["products"][1]["product_category_name"] == ""
    assert (
        json.loads((__import__("pathlib").Path(path) / "manifest.json").read_text())["rows"][
            "orders"
        ]
        == 2
    )


def test_full_snapshot(source, tmp_path):
    assert len(read_snapshot(prepare(source, tmp_path / "p"))["orders"]) == 3


def test_retry_preparation_does_not_overwrite_old_snapshot(source, tmp_path):
    first = prepare(source, tmp_path / "p", "2018-01")
    second = prepare(source, tmp_path / "p", "2018-01")
    assert first != second
    assert read_snapshot(first) == read_snapshot(second)


def test_duplicate_business_key_rejected(source):
    change(source, "order_items", lambda rows: rows.append(rows[0].copy()))
    with pytest.raises(ValueError, match="duplicate"):
        read_snapshot(source)


def test_orphan_rejected(source):
    change(source, "order_items", lambda rows: rows[0].update(product_id="missing"))
    with pytest.raises(ValueError, match="missing products"):
        read_snapshot(source)


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-1", "1.001", "abc"])
def test_bad_money(value):
    with pytest.raises(ValueError):
        normalize(value, "money")


def test_decimal_and_nullable_types():
    assert bind("12.30", "money") == Decimal("12.30")
    assert bind("", "nullable_timestamp") is None
    assert normalize("", "nullable_text") == ""
    with pytest.raises(ValueError):
        normalize("2018-01-01T00:00:00+00:00", "timestamp")


@pytest.mark.parametrize("month", ["2018-1", "2018-13", "2018-01-01", "no"])
def test_invalid_month(source, tmp_path, month):
    with pytest.raises(ValueError, match="YYYY-MM"):
        prepare(source, tmp_path / "p", month)


def test_empty_month(source, tmp_path):
    with pytest.raises(ValueError, match="No orders"):
        prepare(source, tmp_path / "p", "2017-01")


def test_load_all_tables_in_one_transaction(source):
    conn = Mock()
    load_snapshot(source, conn)
    commands = [call.args[0] for call in conn.cursor.return_value.execute.call_args_list]
    assert commands[0] == "BEGIN" and commands[-1] == "COMMIT"
    assert sum(cmd.startswith("DELETE FROM") for cmd in commands) == 5
    assert conn.cursor.return_value.executemany.call_count == 5
    # SQL identifiers come from the source contract, never CLI input.
    assert "ECOMMERCE.RAW.ORDERS" in commands[1]


def test_failed_second_table_rolls_back(source):
    conn = Mock()
    conn.cursor.return_value.executemany.side_effect = [None, RuntimeError("failed")]
    with pytest.raises(RuntimeError):
        load_snapshot(source, conn)
    assert conn.cursor.return_value.execute.call_args.args == ("ROLLBACK",)
    assert not any(c.args == ("COMMIT",) for c in conn.cursor.return_value.execute.call_args_list)


def test_invalid_snapshot_never_connects(source):
    conn = Mock()
    change(source, "orders", lambda rows: rows[0].update(order_status="invented"))
    with pytest.raises(ValueError):
        load_snapshot(source, conn)
    conn.cursor.assert_not_called()
