-- Grain: one order, including canceled orders and orders without items.
with flags as (
    select order_id, customer_id, order_status,
        order_purchase_timestamp, order_delivered_customer_date, order_estimated_delivery_date,
        order_purchase_timestamp::date as purchase_date_key,
        order_delivered_customer_date::date as delivery_date_key,
        order_estimated_delivery_date::date as estimated_date_key,
        order_status = 'delivered'
            and order_delivered_customer_date is not null
            and order_delivered_customer_date >= order_purchase_timestamp as has_valid_delivery
    from {{ ref('stg_orders') }}
)
select *,
    case when has_valid_delivery then
        datediff('second', order_purchase_timestamp, order_delivered_customer_date)/86400.0
    end as delivery_days,
    case when has_valid_delivery and estimated_date_key is not null then
        delivery_date_key > estimated_date_key
    end as is_late,
    case when has_valid_delivery and estimated_date_key is not null then
        greatest(datediff('day', estimated_date_key, delivery_date_key),0)
    end as days_late
from flags
