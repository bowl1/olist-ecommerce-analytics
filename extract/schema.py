"""Columns we use from the five official Olist CSV files."""

TABLES = {
    "orders": {
        "file": "olist_orders_dataset.csv",
        "key": ["order_id"],
        "columns": {
            "order_id": "text",
            "customer_id": "text",
            "order_status": "text",
            "order_purchase_timestamp": "timestamp",
            "order_delivered_customer_date": "nullable_timestamp",
            "order_estimated_delivery_date": "nullable_timestamp",
        },
    },
    "order_items": {
        "file": "olist_order_items_dataset.csv",
        "key": ["order_id", "order_item_id"],
        "columns": {
            "order_id": "text",
            "order_item_id": "integer",
            "product_id": "text",
            "seller_id": "text",
            "price": "money",
            "freight_value": "money",
        },
    },
    "customers": {
        "file": "olist_customers_dataset.csv",
        "key": ["customer_id"],
        "columns": {
            "customer_id": "text",
            "customer_unique_id": "text",
            "customer_zip_code_prefix": "text",
            "customer_city": "text",
            "customer_state": "text",
        },
    },
    "products": {
        "file": "olist_products_dataset.csv",
        "key": ["product_id"],
        "columns": {"product_id": "text", "product_category_name": "nullable_text"},
    },
    "sellers": {
        "file": "olist_sellers_dataset.csv",
        "key": ["seller_id"],
        "columns": {
            "seller_id": "text",
            "seller_zip_code_prefix": "text",
            "seller_city": "text",
            "seller_state": "text",
        },
    },
}
STATUSES = [
    "approved",
    "canceled",
    "created",
    "delivered",
    "invoiced",
    "processing",
    "shipped",
    "unavailable",
]
