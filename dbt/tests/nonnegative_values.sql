select * from {{ ref('fct_order_items') }}
where item_value_brl < 0 or freight_value_brl < 0
