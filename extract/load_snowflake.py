"""Replace five RAW tables together. Re-running a snapshot does not duplicate rows."""

import argparse
from datetime import datetime
from decimal import Decimal

from extract.prepare import read_snapshot
from extract.schema import TABLES
from extract.config import snowflake_settings


def connect():
    settings = snowflake_settings()
    import snowflake.connector

    return snowflake.connector.connect(
        **settings,
        warehouse="ECOMMERCE_WH",
        database="ECOMMERCE",
        schema="RAW",
    )


def bind(value, kind):
    if value == "" and kind.startswith("nullable_"):
        return None
    if kind.endswith("timestamp"):
        return datetime.fromisoformat(value)
    if kind == "money":
        return Decimal(value)
    if kind == "integer":
        return int(value)
    return value


def load_snapshot(directory, connection=None):
    tables = read_snapshot(directory)  # Validate everything before any DELETE.
    owned = connection is None
    conn = connection or connect()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN")
        for name, spec in TABLES.items():
            table = "ECOMMERCE.RAW." + name.upper()
            columns = list(spec["columns"])
            cursor.execute(f"DELETE FROM {table}")
            sql = (
                f"INSERT INTO {table} ("
                + ",".join(columns)
                + ") VALUES ("
                + ",".join(["%s"] * len(columns))
                + ")"
            )
            rows = tables[name]
            for offset in range(0, len(rows), 1000):
                values = [
                    tuple(bind(row[c], spec["columns"][c]) for c in columns)
                    for row in rows[offset : offset + 1000]
                ]
                cursor.executemany(sql, values)
        cursor.execute("COMMIT")
    except Exception:
        cursor.execute("ROLLBACK")
        raise
    finally:
        cursor.close()
        if owned:
            conn.close()
    print("Loaded five RAW tables; run dbt build next.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_dir")
    load_snapshot(parser.parse_args().snapshot_dir)
