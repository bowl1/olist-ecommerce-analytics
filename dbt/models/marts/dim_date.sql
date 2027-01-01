-- Include purchase, actual delivery and promised delivery dates as role-playing dates.
with dates as (
    select order_purchase_timestamp::date as date_key from {{ ref('stg_orders') }}
    union select order_delivered_customer_date::date from {{ ref('stg_orders') }}
    union select order_estimated_delivery_date::date from {{ ref('stg_orders') }}
)
select date_key, year(date_key) as year, month(date_key) as month,
    dayofweekiso(date_key) as weekday, dayofweekiso(date_key) in (6,7) as is_weekend
from dates where date_key is not null
