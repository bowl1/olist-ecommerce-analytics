-- Run once in Snowsight as SYSADMIN. Separate from any old ENERGY database.
use role SYSADMIN;
create warehouse if not exists ECOMMERCE_WH warehouse_size='XSMALL' auto_suspend=60 auto_resume=true initially_suspended=true;
create database if not exists ECOMMERCE;
create schema if not exists ECOMMERCE.RAW;
create schema if not exists ECOMMERCE.STAGING;
create schema if not exists ECOMMERCE.MARTS;
create table if not exists ECOMMERCE.RAW.ORDERS (
    order_id varchar,
    customer_id varchar,
    order_status varchar,
    order_purchase_timestamp timestamp_ntz,
    order_delivered_customer_date timestamp_ntz,
    order_estimated_delivery_date timestamp_ntz
);
create table if not exists ECOMMERCE.RAW.ORDER_ITEMS (
    order_id varchar,
    order_item_id integer,
    product_id varchar,
    seller_id varchar,
    price number(14,2),
    freight_value number(14,2)
);
create table if not exists ECOMMERCE.RAW.CUSTOMERS (
    customer_id varchar,
    customer_unique_id varchar,
    customer_zip_code_prefix varchar,
    customer_city varchar,
    customer_state varchar
);
create table if not exists ECOMMERCE.RAW.PRODUCTS (
    product_id varchar,
    product_category_name varchar
);
create table if not exists ECOMMERCE.RAW.SELLERS (
    seller_id varchar,
    seller_zip_code_prefix varchar,
    seller_city varchar,
    seller_state varchar
);
