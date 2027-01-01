select * from {{ ref('fct_order_delivery') }}
where delivery_days < 0 or days_late < 0
    or (not has_valid_delivery and (delivery_days is not null or is_late is not null))
