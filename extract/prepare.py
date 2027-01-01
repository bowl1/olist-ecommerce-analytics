"""Validate five downloaded CSVs and create a consistent full/month snapshot."""

import argparse
import csv
import json
import shutil
import tempfile
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from extract.schema import STATUSES, TABLES


def normalize(value, kind):
    value = value.strip()
    if not value and kind.startswith("nullable_"):
        return ""
    if not value:
        raise ValueError("Required value is empty")
    if kind.endswith("timestamp"):
        stamp = datetime.fromisoformat(value)
        if stamp.tzinfo is not None:
            raise ValueError(
                "Olist timestamps must remain source-local, without invented UTC offsets"
            )
        return stamp.isoformat(sep=" ")
    if kind == "integer":
        number = int(value)
        if number < 1:
            raise ValueError("Item sequence must be positive")
        return str(number)
    if kind == "money":
        try:
            number = Decimal(value)
        except InvalidOperation as error:
            raise ValueError("Invalid money") from error
        if not number.is_finite() or number < 0 or number != number.quantize(Decimal("0.01")):
            raise ValueError("Money must be finite, nonnegative, and have at most two decimals")
        return format(number, ".2f")
    return value


def read_table(directory, name):
    spec = TABLES[name]
    path = Path(directory) / spec["file"]
    seen, rows = set(), []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not set(spec["columns"]) <= set(reader.fieldnames or []):
            raise ValueError(f"{path.name}: missing columns; check the original Olist download")
        for line, source in enumerate(reader, 2):
            try:
                row = {
                    column: normalize(source[column], kind)
                    for column, kind in spec["columns"].items()
                }
            except (ValueError, TypeError, AttributeError) as error:
                raise ValueError(f"{path.name} line {line}: {error}") from error
            key = tuple(row[column] for column in spec["key"])
            if key in seen:
                raise ValueError(f"{path.name}: duplicate business key {key}")
            seen.add(key)
            rows.append(row)
    if not rows:
        raise ValueError(f"{path.name} is empty")
    return rows


def validate_relations(tables):
    keys = {name: {row[TABLES[name]["key"][0]] for row in rows} for name, rows in tables.items()}
    for row in tables["orders"]:
        if row["customer_id"] not in keys["customers"]:
            raise ValueError("Order references a missing customer")
        if row["order_status"] not in STATUSES:
            raise ValueError("Unknown order status")
    for row in tables["order_items"]:
        for column, parent in [
            ("order_id", "orders"),
            ("product_id", "products"),
            ("seller_id", "sellers"),
        ]:
            if row[column] not in keys[parent]:
                raise ValueError(f"Item references a missing {parent}")


def read_snapshot(directory):
    tables = {name: read_table(directory, name) for name in TABLES}
    validate_relations(tables)
    return tables


def prepare(source_dir="data/source", output_dir="data/prepared", month=None):
    if month:
        try:
            parsed = datetime.strptime(month, "%Y-%m")
            if parsed.strftime("%Y-%m") != month:
                raise ValueError()
        except ValueError as error:
            raise ValueError("Month must use YYYY-MM") from error
    tables = read_snapshot(source_dir)
    if month:
        tables["orders"] = [
            r for r in tables["orders"] if r["order_purchase_timestamp"][:7] == month
        ]
        if not tables["orders"]:
            raise ValueError(f"No orders found for {month}")
        order_ids = {r["order_id"] for r in tables["orders"]}
        tables["order_items"] = [r for r in tables["order_items"] if r["order_id"] in order_ids]
        if not tables["order_items"]:
            raise ValueError("Selected month has no order items; choose a different month")
        # Dimensions are filtered by referenced IDs, not by their own nonexistent dates.
        for name, child, key in [
            ("customers", "orders", "customer_id"),
            ("products", "order_items", "product_id"),
            ("sellers", "order_items", "seller_id"),
        ]:
            ids = {r[key] for r in tables[child]}
            tables[name] = [r for r in tables[name] if r[key] in ids]
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    # Each successful run gets a new directory. Failed preparation cannot corrupt an old snapshot.
    run = Path(tempfile.mkdtemp(prefix=(month or "all") + "-", dir=root))
    try:
        for name, rows in tables.items():
            with (run / TABLES[name]["file"]).open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=TABLES[name]["columns"])
                writer.writeheader()
                writer.writerows(rows)
        (run / "manifest.json").write_text(
            json.dumps(
                {
                    "source": "Olist / Kaggle",
                    "month": month,
                    "rows": {k: len(v) for k, v in tables.items()},
                },
                indent=2,
            )
        )
    except Exception:
        shutil.rmtree(run)
        raise
    print(f"Prepared snapshot: {run}")
    return str(run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", default="data/source")
    parser.add_argument("--output-dir", default="data/prepared")
    parser.add_argument("--month", help="Optional historical purchase month, YYYY-MM")
    args = parser.parse_args()
    prepare(args.source_dir, args.output_dir, args.month)
