# Olist E-commerce Sales and Delivery Analytics

An end-to-end analytics pipeline that turns five raw order tables from Olist, a Brazilian e-commerce platform, into tested, reconciled reporting. Python validates and loads the data, dbt builds a star schema in Snowflake, Airflow orchestrates the run, and Power BI presents the results.

**Tech stack:** Python · Snowflake · dbt · Airflow · Docker · Power BI

**[View the interactive Power BI report](https://app.powerbi.com/view?r=eyJrIjoiYThjNjY1MWMtMzcwYS00YmMyLTg5ZWYtODMwMzhhN2ViMTI0IiwidCI6IjFkNTUyY2EyLTQwMDAtNDc4OC1iOGMyLWM1ZDhmNTljNGQzNCIsImMiOjEwfQ%3D%3D&pageName=7798e14abb38e120a000)** (no sign-in required) 

[![Power BI overview page showing orders, delivered item value, late rate, average delivery days and daily trends](docs/images/overview.png)](https://app.powerbi.com/view?r=eyJrIjoiYThjNjY1MWMtMzcwYS00YmMyLTg5ZWYtODMwMzhhN2ViMTI0IiwidCI6IjFkNTUyY2EyLTQwMDAtNDc4OC1iOGMyLWM1ZDhmNTljNGQzNCIsImMiOjEwfQ%3D%3D&pageName=7798e14abb38e120a000)

| Data volume | Data quality | End-to-end run | Report reconciliation |
|---|---|---|---|
| 99,441 orders validated; the analysis covers the 7,269 placed in January 2018 | 44/44 dbt build steps passed (11 models, 33 data tests) | 3 Airflow tasks in about 74 seconds | 8 headline metrics match between Snowflake and Power BI |

## Key findings

These findings cover orders placed in January 2018. Amounts are in Brazilian reais (BRL).

- **Orders placed in the second half of the month were late more often.** The late rate was 5.7% for the month (403 of 7,069), rising from 3.8% for orders placed on days 1–15 to 7.4% for days 16–31. It peaked at 12.7% on January 24.
- **Sales were concentrated in a few categories.** The top 5 of 67 categories generated 41.9% of delivered item value, led by sports and leisure (`esporte_lazer`).
- **Customers outside São Paulo state faced a heavier freight burden.** Freight equaled 13.5% of item value in São Paulo and 18.6% across all other states. São Paulo accounted for 39.9% of delivered item value.
- **Late deliveries were unevenly spread across sellers.** Of the 164 sellers with at least 10 eligible orders, 64 had no late orders, while 10 had a late rate of 15% or more.

These are descriptive results for a single month. They do not explain why deliveries were late and may not hold for other months.

## Report pages

| Product sales | Seller performance | Regional logistics |
|---|---|---|
| [![Delivered item value by product category](docs/images/product-sales.png)](docs/images/product-sales.png) | [![Sellers ranked by late rate](docs/images/seller-performance.png)](docs/images/seller-performance.png) | [![Freight and late rate by state](docs/images/regional-logistics.png)](docs/images/regional-logistics.png) |

Click an image to view it at full size.

## Architecture

```mermaid
flowchart LR
    A[Olist CSV<br/>5 source tables] --> B[Python<br/>validation and monthly snapshot]
    B --> C[(Snowflake RAW)]
    C --> D[dbt STAGING<br/>5 views]
    D --> E[dbt MARTS<br/>4 dimensions + 2 facts]
    E --> F[Six-table export]
    F --> G[Power BI<br/>semantic model and report]
    H[Airflow] -. orchestrates .-> B
    H -. orchestrates .-> C
    H -. orchestrates .-> E
```

Airflow runs validation, loading and the dbt build. Exporting to Power BI is a separate manual step.

![Airflow run with prepare_csv, load_snowflake and dbt_build all successful](docs/images/airflow-run.png)

*A complete run against Snowflake on 2026-12-19, finished in 1 minute 14 seconds.*

## Design decisions

**Two fact tables prevent double counting.** One order can contain several items, so joining everything before aggregating would inflate order counts and skew delivery averages. Amounts live in `fct_order_items` at item level, and delivery outcomes live in `fct_order_delivery` at order level. Both share the customer and date dimensions.

**Unknown does not mean on time.** If an order has not been delivered or has invalid dates, `is_late` stays `NULL` and the order is left out of the late rate. Delivery on the estimated date counts as on time.

**Reruns do not create duplicates, and failures do not leave partial data.** All five tables must pass validation before any write. They are then replaced in a single transaction, which rolls back if any step fails.

**Only complete exports are published.** Each export writes to a new directory. `latest.txt` is updated only after all six tables succeed, so a failed export is never treated as the latest version.

**Late orders are not blamed on a single seller.** An order with several sellers counts toward each of them. Seller metrics therefore describe the orders a seller took part in, and cannot be summed to get the total number of orders.

## Data model: star schema

The MARTS layer contains two star schemas that share the customer and date dimensions. `fct_order_items` joins to all four dimensions, and `fct_order_delivery` joins to customer and date.

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FCT_ORDER_ITEMS : customer_id
    DIM_PRODUCT ||--o{ FCT_ORDER_ITEMS : product_id
    DIM_SELLER ||--o{ FCT_ORDER_ITEMS : seller_id
    DIM_DATE ||--o{ FCT_ORDER_ITEMS : purchase_date_key
    DIM_CUSTOMER ||--o{ FCT_ORDER_DELIVERY : customer_id
    DIM_DATE ||--o{ FCT_ORDER_DELIVERY : purchase_date_key
```

| Table | One row per | Main contents |
|---|---|---|
| `dim_customer` | Customer record for an order | City and state; use `customer_unique_id` to identify the same person across orders |
| `dim_product` | Product | Category in Portuguese, or `unknown` if missing |
| `dim_seller` | Seller | City and state |
| `dim_date` | Date | Year, month, weekday and weekend flag |
| `fct_order_items` | Item within an order | Item value and freight |
| `fct_order_delivery` | Order | Order status, delivery days and late flag |

Both fact tables join to `dim_date` on purchase date. Canceled orders and orders without items are kept in `fct_order_delivery`.

The dbt lineage below runs from RAW sources through STAGING views to MARTS models, with three custom data tests on the far right.

![dbt lineage from five sources through staging to four dimensions and two facts, with three data tests](docs/images/dbt-lineage.png)

The resulting Snowflake objects are 5 RAW tables, 5 STAGING views and 6 MARTS tables.

<img src="docs/images/snowflake-objects.png" alt="RAW, STAGING and MARTS objects in the Snowflake ECOMMERCE database" width="300">

## Metric definitions

| Metric | Definition |
|---|---|
| Orders | Orders in any status, including canceled |
| Delivered item value | Total item price for orders with status `delivered`, excluding freight |
| Freight-to-item ratio | Total freight ÷ total item value for delivered orders, not an average of row-level ratios |
| Average delivery days | Average days from purchase to delivery, for valid deliveries only |
| Late rate | Late orders ÷ eligible orders; an order is late if it arrives after its estimated delivery date |

A valid delivery has status `delivered` and a delivery time that is present and not earlier than the purchase time. An eligible order is a valid delivery that also has an estimated delivery date.

## Testing and reconciliation

| Stage | Checks |
|---|---|
| Before loading (Python) | Missing fields, duplicate keys, invalid amounts and orphaned foreign keys |
| After modeling (dbt) | Uniqueness, non-null values, relationships, accepted order statuses, and row count and amount reconciliation |
| Code (pytest) | Month filtering, transaction rollback and export logic; no cloud account needed |
| Report (Power BI) | 8 headline metrics compared with Snowflake SQL, plus a spot check of one seller |


## Quick start

You need Python 3.10 or later. Download the dataset from [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and place the orders, order items, customers, products and sellers CSV files in `data/source/`. You can then run validation and tests without a cloud account:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m extract.prepare --month 2018-01
pytest -q
```

### Full pipeline

This requires a Snowflake account with key-pair authentication and uses Snowflake credits.

1. Run [snowflake/setup.sql](snowflake/setup.sql) in Snowsight.
2. Copy `.env.example` to `.env` and `dbt/profiles.example.yml` to `dbt/profiles.yml`. Fill in `.env` and place your private key at `secrets/snowflake.p8`.
3. Load a snapshot, build the models and export the tables for Power BI:

```bash
pip install -e '.[snowflake,dbt]'
python -m extract.load_snowflake data/prepared/<snapshot-directory>
python -m extract.run_dbt build
python -m extract.export_powerbi
```

To run validation, loading and the dbt build with Airflow instead, copy `airflow/.env.example` to `airflow/.env` and fill in every value. Then start the services and trigger `olist_pipeline` at `http://localhost:8080`:

```bash
docker compose -f airflow/docker-compose.yaml run --rm init
docker compose -f airflow/docker-compose.yaml up -d webserver scheduler
```

## Project structure

```text
extract/     Validation, loading and export
dbt/         Staging and marts models, data tests
airflow/     DAG and Docker environment
powerbi/     DAX measures and reconciliation SQL
snowflake/   Database and table setup
tests/       Python tests
docs/        Screenshots
```

## Limitations and next steps

- Each load replaces the previous snapshot. Incremental monthly loading is the next step toward multi-month trend analysis.


## Data source and license

The data comes from the [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) published by Olist under CC BY-NC-SA 4.0. This project is for learning and non-commercial demonstration only. Any redistribution of the data or derived data must keep the attribution and license. Raw data and credentials are not included in this repository.
