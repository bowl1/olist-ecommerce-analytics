-- Grain: one order item. Never join payment/review rows into this fact.
select i.order_id || '-' || i.order_item_id::varchar as order_item_key,
    i.order_id, i.order_item_id, i.product_id, i.seller_id, o.customer_id,
    o.order_purchase_timestamp::date as purchase_date_key, o.order_status,
    i.price as item_value_brl, i.freight_value as freight_value_brl,
    i.price + i.freight_value as item_total_brl
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o on i.order_id = o.order_id
