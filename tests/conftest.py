import csv

import pytest
from extract.schema import TABLES


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    tables = {
        "orders": [
            dict(
                order_id="o1",
                customer_id="c1",
                order_status="delivered",
                order_purchase_timestamp="2018-01-10 10:00:00",
                order_delivered_customer_date="2018-02-01 20:00:00",
                order_estimated_delivery_date="2018-02-01 00:00:00",
            ),
            dict(
                order_id="o2",
                customer_id="c2",
                order_status="canceled",
                order_purchase_timestamp="2018-01-11 10:00:00",
                order_delivered_customer_date="",
                order_estimated_delivery_date="",
            ),
            dict(
                order_id="o3",
                customer_id="c3",
                order_status="delivered",
                order_purchase_timestamp="2018-02-10 10:00:00",
                order_delivered_customer_date="2018-02-12 10:00:00",
                order_estimated_delivery_date="2018-02-11 00:00:00",
            ),
        ],
        "order_items": [
            dict(
                order_id="o1",
                order_item_id="1",
                product_id="p1",
                seller_id="s1",
                price="10.00",
                freight_value="2.00",
            ),
            dict(
                order_id="o1",
                order_item_id="2",
                product_id="p2",
                seller_id="s1",
                price="20.00",
                freight_value="3.00",
            ),
            dict(
                order_id="o3",
                order_item_id="1",
                product_id="p1",
                seller_id="s2",
                price="40.00",
                freight_value="5.00",
            ),
        ],
        "customers": [
            dict(
                customer_id=f"c{i}",
                customer_unique_id="person1" if i < 3 else "person2",
                customer_zip_code_prefix="01234",
                customer_city="sao paulo",
                customer_state="SP",
            )
            for i in [1, 2, 3]
        ],
        "products": [
            dict(product_id="p1", product_category_name="electronics"),
            dict(product_id="p2", product_category_name=""),
        ],
        "sellers": [
            dict(
                seller_id=f"s{i}",
                seller_zip_code_prefix="01234",
                seller_city="sao paulo",
                seller_state="SP",
            )
            for i in [1, 2]
        ],
    }
    for name, rows in tables.items():
        with (root / TABLES[name]["file"]).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=TABLES[name]["columns"])
            writer.writeheader()
            writer.writerows(rows)
    return root
