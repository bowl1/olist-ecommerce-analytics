"""Optional CSV handoff of the six MARTS tables to one Power BI semantic model."""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from extract.load_snowflake import connect

TABLES = (
    "dim_customer",
    "dim_product",
    "dim_seller",
    "dim_date",
    "fct_order_items",
    "fct_order_delivery",
)


def export(output_dir="data/powerbi", connection=None):
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    run = root / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run.mkdir()
    owned = connection is None
    conn = connection or connect()
    cursor = conn.cursor()
    counts = {}
    try:
        for table in TABLES:
            cursor.execute(f"SELECT * FROM ECOMMERCE.MARTS.{table.upper()}")
            columns = [column[0].lower() for column in cursor.description]
            count = 0
            with (run / (table + ".csv")).open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(columns)
                while rows := cursor.fetchmany(1000):
                    writer.writerows(rows)
                    count += len(rows)
            counts[table] = count
        (run / "manifest.json").write_text(
            json.dumps(
                {
                    "source": "ECOMMERCE.MARTS / Olist",
                    "exported_at_utc": datetime.now(timezone.utc).isoformat(),
                    "currency": "BRL",
                    "rows": counts,
                    "nulls": "Empty CSV values are NULL; do not replace missing is_late with false.",
                    "usage": "Import all six tables into ONE semantic model and configure relationships.",
                },
                indent=2,
            )
        )
        pointer = root / "latest.tmp"
        pointer.write_text(run.name)
        pointer.replace(root / "latest.txt")
    finally:
        cursor.close()
        if owned:
            conn.close()
    print(f"Power BI CSV export ready: {run}")
    return str(run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="data/powerbi")
    export(parser.parse_args().output_dir)
